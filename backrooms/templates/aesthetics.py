"""
Seeded aesthetic sampling for conversation templates.

Draws palettes, glyph families, compositions, and constraints from
``aesthetic_pools.json`` so gallery/environment prompts can change
materials every run while remaining reproducible from a seed.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

POOLS_PATH = Path(__file__).parent / "aesthetic_pools.json"

Color = Union[int, Tuple[int, int, int]]

PLACEHOLDER_KEYS = (
    "palette_name",
    "palette_swatch",
    "palette_escapes",
    "charset_names",
    "glyphs",
    "reserve_glyphs",
    "composition",
    "composition_id",
    "constraint",
    "constraint_id",
    "constraint_table",
    "avoid",
    "emission_id",
    "theme",
    "theme_id",
    "year",
    "room",
    "room_id",
    "service",
    "page",
    "seed",
    "seed_emission",
    "actor_sigil",
)


def _load_pools(path: Optional[Path] = None) -> Dict[str, Any]:
    pools_path = path or POOLS_PATH
    with open(pools_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def hsl_to_rgb(hue: float, saturation: float, lightness: float) -> Tuple[int, int, int]:
    """Convert HSL (h in [0,1], s/l in [0,1]) to 8-bit RGB."""
    if saturation == 0:
        channel = int(round(lightness * 255))
        return channel, channel, channel

    def hue_to_channel(p: float, q: float, t: float) -> float:
        if t < 0:
            t += 1
        if t > 1:
            t -= 1
        if t < 1 / 6:
            return p + (q - p) * 6 * t
        if t < 1 / 2:
            return q
        if t < 2 / 3:
            return p + (q - p) * (2 / 3 - t) * 6
        return p

    q = lightness * (1 + saturation) if lightness < 0.5 else lightness + saturation - lightness * saturation
    p = 2 * lightness - q
    r = hue_to_channel(p, q, hue + 1 / 3)
    g = hue_to_channel(p, q, hue)
    b = hue_to_channel(p, q, hue - 1 / 3)
    return (
        int(round(r * 255)),
        int(round(g * 255)),
        int(round(b * 255)),
    )


def ansi_wrap(color: Color, text: str, background: bool = False) -> str:
    """Wrap text in a 256-color or truecolor ANSI sequence and reset."""
    prefix = 48 if background else 38
    if isinstance(color, tuple):
        r, g, b = color
        return f"\x1b[{prefix};2;{r};{g};{b}m{text}\x1b[0m"
    return f"\x1b[{prefix};5;{int(color)}m{text}\x1b[0m"


def color_escape(color: Color, background: bool = False) -> str:
    """Human-readable escape body (without CSI) for prompts."""
    prefix = 48 if background else 38
    if isinstance(color, tuple):
        r, g, b = color
        return f"{prefix};2;{r};{g};{b}"
    return f"{prefix};5;{int(color)}"


def localized(entry: Any, language: str, fallback: str = "") -> str:
    """Pick a language string from a dict ``{en, es}`` or return a string as-is."""
    if isinstance(entry, dict):
        if language in entry:
            return str(entry[language])
        if "en" in entry:
            return str(entry["en"])
        return fallback
    if entry is None:
        return fallback
    return str(entry)


def glyph_chars(raw: str, limit: int = 48) -> str:
    """Collapse a glyph string to distinct visible characters."""
    chars: List[str] = []
    seen = set()
    for char in raw:
        if char.isspace():
            continue
        if char in seen:
            continue
        seen.add(char)
        chars.append(char)
        if len(chars) >= limit:
            break
    return " ".join(chars)


def substitute_placeholders(text: str, variables: Dict[str, str]) -> str:
    """
    Replace ``{known_key}`` placeholders without using ``str.format``.

    Unknown braces (ASCII art, ANSI fragments) are left intact.
    """
    if not text or not variables:
        return text

    import re

    pattern = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")

    def replacer(match: re.Match) -> str:
        key = match.group(1)
        if key in variables:
            return str(variables[key])
        return match.group(0)

    return pattern.sub(replacer, text)


def text_needs_aesthetics(text: str) -> bool:
    """True if ``text`` contains any aesthetic placeholder."""
    if not text:
        return False
    return any(f"{{{key}}}" in text for key in PLACEHOLDER_KEYS)


@dataclass
class AestheticOverrides:
    """Optional locks from CLI / batch config."""

    seed: Optional[int] = None
    palette: Optional[str] = None
    charset: Optional[str] = None
    composition: Optional[str] = None


@dataclass
class SampledAesthetics:
    """One draw from the pools."""

    variables: Dict[str, str]
    meta: Dict[str, Any] = field(default_factory=dict)

    def as_log_event(self) -> Dict[str, Any]:
        return dict(self.meta)


class AestheticSampler:
    """Seeded sampler over aesthetic pools."""

    def __init__(
        self,
        seed: Optional[int] = None,
        language: str = "en",
        pools: Optional[Dict[str, Any]] = None,
        pools_path: Optional[Path] = None,
    ):
        self.language = language if language in ("en", "es") else "en"
        self.pools = pools if pools is not None else _load_pools(pools_path)
        self.used_seed = int(seed) if seed is not None else random.randrange(1, 2**31)
        self.rng = random.Random(self.used_seed)

    def child(self, actor_index: int) -> "AestheticSampler":
        """Independent stream for per-actor sampling, derived from the same seed."""
        child_seed = (self.used_seed + (actor_index + 1) * 1_000_003) % (2**31 - 1)
        if child_seed == 0:
            child_seed = 1
        return AestheticSampler(
            seed=child_seed,
            language=self.language,
            pools=self.pools,
        )

    def sample(
        self,
        spec: Optional[Dict[str, Any]] = None,
        actor_index: int = 0,
        overrides: Optional[AestheticOverrides] = None,
    ) -> SampledAesthetics:
        """Draw one aesthetic bundle according to a template spec."""
        spec = spec or {}
        overrides = overrides or AestheticOverrides()
        lock = spec.get("lock") or {}

        palette_group = spec.get("palette_group", "all")
        charset_group = spec.get("charset_group", "all")
        n_charsets = int(spec.get("n_charsets", 2))
        n_charsets = max(1, min(n_charsets, 4))
        emit_seed = bool(spec.get("emit_seed", True))
        truecolor_ok = bool(spec.get("allow_truecolor", True)) and palette_group not in (
            "teletext",
        )

        palette_name, palette_colors, palette_desc, palette_mode = self._pick_palette(
            palette_group,
            locked=overrides.palette or lock.get("palette"),
            allow_truecolor=truecolor_ok,
        )
        charset_ids, charset_descs, working, reserve = self._pick_charsets(
            charset_group,
            n_charsets,
            locked=overrides.charset or lock.get("charset"),
        )
        composition_id, composition = self._pick_labeled(
            "compositions",
            locked=overrides.composition or lock.get("composition"),
        )
        constraint_id, constraint = self._pick_labeled("constraints")
        theme_id, theme = self._pick_labeled("themes")
        room_id, room = self._pick_labeled("rooms")
        year = self.rng.choice(self.pools.get("years") or ["2084"])
        service = self.rng.choice(self.pools.get("services") or ["CEFAX-NIGHT"])
        page = f"{self.rng.randint(100, 899)}{self.rng.choice(list('ABCDEFGH'))}"
        emission_id = (
            f"{room_id[:3].upper()}{self.rng.randint(10, 99)}."
            f"{self.rng.randint(100, 999):03d}"
        )
        actor_sigil = self._actor_sigil(actor_index, working)

        swatch = self._swatch(palette_colors)
        escapes = " · ".join(color_escape(color) for color in palette_colors[:8])
        avoid = localized(self.pools.get("overused", {}), self.language)
        constraint_table = self._constraint_table()

        variables: Dict[str, str] = {
            "palette_name": palette_name,
            "palette_swatch": swatch,
            "palette_escapes": escapes,
            "charset_names": ", ".join(charset_descs),
            "glyphs": working,
            "reserve_glyphs": reserve,
            "composition": composition,
            "composition_id": composition_id,
            "constraint": constraint,
            "constraint_id": constraint_id,
            "constraint_table": constraint_table,
            "avoid": avoid,
            "emission_id": emission_id,
            "theme": theme,
            "theme_id": theme_id,
            "year": str(year),
            "room": room,
            "room_id": room_id,
            "service": service,
            "page": page,
            "seed": str(self.used_seed),
            "actor_sigil": actor_sigil,
            "seed_emission": "",
        }

        if emit_seed:
            variables["seed_emission"] = self._seed_emission(
                composition_id=composition_id,
                colors=palette_colors,
                glyphs=working.replace(" ", ""),
                room=room,
                emission_id=emission_id,
                service=service,
                page=page,
                constraint_id=constraint_id,
            )

        meta = {
            "seed": self.used_seed,
            "language": self.language,
            "scope": spec.get("scope", "shared"),
            "actor_index": actor_index,
            "palette": palette_name,
            "palette_mode": palette_mode,
            "charsets": charset_ids,
            "composition": composition_id,
            "constraint": constraint_id,
            "theme": theme_id,
            "room": room_id,
            "year": str(year),
            "emission_id": emission_id,
        }
        return SampledAesthetics(variables=variables, meta=meta)

    def sample_for_actors(
        self,
        spec: Optional[Dict[str, Any]],
        n_actors: int,
        overrides: Optional[AestheticOverrides] = None,
    ) -> Tuple[List[SampledAesthetics], Dict[str, Any]]:
        """Sample shared or per-actor aesthetics. Returns (per actor, session meta)."""
        spec = spec or {}
        scope = spec.get("scope", "shared")
        samples: List[SampledAesthetics] = []

        if scope == "per_actor":
            for index in range(n_actors):
                samples.append(self.child(index).sample(spec, actor_index=index, overrides=overrides))
        else:
            shared = self.sample(spec, actor_index=0, overrides=overrides)
            samples = [shared for _ in range(n_actors)]

        session_meta = {
            "seed": self.used_seed,
            "scope": scope,
            "language": self.language,
            "actors": [sample.meta for sample in samples],
        }
        return samples, session_meta

    def list_catalog(self) -> Dict[str, List[str]]:
        """Names of palettes, charsets, compositions, constraints, groups."""
        return {
            "palettes": sorted(self.pools.get("palettes", {}).keys()),
            "palette_groups": sorted(self.pools.get("palette_groups", {}).keys()),
            "charsets": sorted(self.pools.get("charsets", {}).keys()),
            "charset_groups": sorted(self.pools.get("charset_groups", {}).keys()),
            "compositions": sorted(self.pools.get("compositions", {}).keys()),
            "constraints": sorted(self.pools.get("constraints", {}).keys()),
            "themes": sorted(self.pools.get("themes", {}).keys()),
            "rooms": sorted(self.pools.get("rooms", {}).keys()),
        }

    def _pick_palette(
        self,
        group: str,
        locked: Optional[str] = None,
        allow_truecolor: bool = True,
    ) -> Tuple[str, List[Color], str, str]:
        palettes = self.pools.get("palettes", {})
        groups = self.pools.get("palette_groups", {})

        if locked:
            if locked == "generated" or locked.startswith("hsl_"):
                return self._generated_palette()
            if locked not in palettes:
                raise ValueError(
                    f"Unknown palette '{locked}'. "
                    f"Available: {', '.join(sorted(palettes))}"
                )
            data = palettes[locked]
            colors: List[Color] = list(data.get("colors") or [250])
            return locked, colors, localized(data, self.language, locked), "indexed"

        if allow_truecolor and self.rng.random() < 0.28:
            return self._generated_palette()

        names = list(groups.get(group) or groups.get("all") or palettes.keys())
        names = [name for name in names if name in palettes]
        if not names:
            names = list(palettes.keys())
        chosen = self.rng.choice(names)
        data = palettes[chosen]
        colors = list(data.get("colors") or [250])
        return chosen, colors, localized(data, self.language, chosen), "indexed"

    def _generated_palette(self) -> Tuple[str, List[Color], str, str]:
        hue = self.rng.random()
        saturation = 0.35 + self.rng.random() * 0.5
        n_stops = self.rng.randint(5, 8)
        colors: List[Color] = []
        for index in range(n_stops):
            lightness = 0.12 + (0.72 * index / max(n_stops - 1, 1))
            walk = (hue + self.rng.uniform(-0.04, 0.04)) % 1.0
            colors.append(hsl_to_rgb(walk, saturation, lightness))
        degrees = int(hue * 360)
        name = f"hsl_anchor_{degrees}"
        if self.language == "es":
            desc = f"{name} — degradado truecolor anclado en matiz {degrees}°"
        else:
            desc = f"{name} — truecolor wash anchored at hue {degrees}°"
        return name, colors, desc, "truecolor"

    def _pick_charsets(
        self,
        group: str,
        n_charsets: int,
        locked: Optional[str] = None,
    ) -> Tuple[List[str], List[str], str, str]:
        charsets = self.pools.get("charsets", {})
        groups = self.pools.get("charset_groups", {})
        names = list(groups.get(group) or groups.get("all") or charsets.keys())
        names = [name for name in names if name in charsets]
        if not names:
            names = list(charsets.keys())

        chosen: List[str] = []
        if locked:
            if locked not in charsets:
                raise ValueError(
                    f"Unknown charset '{locked}'. "
                    f"Available: {', '.join(sorted(charsets))}"
                )
            chosen.append(locked)
            remaining = [name for name in names if name != locked]
            extra = min(max(n_charsets - 1, 0), len(remaining))
            if extra:
                chosen.extend(self.rng.sample(remaining, extra))
        else:
            k = min(n_charsets, len(names))
            chosen = self.rng.sample(names, k)

        descriptions = [localized(charsets[name], self.language, name) for name in chosen]
        working_source = chosen[0]
        reserve_source = chosen[1] if len(chosen) > 1 else chosen[0]
        working = glyph_chars(charsets[working_source].get("glyphs", ""), limit=36)
        reserve = glyph_chars(charsets[reserve_source].get("glyphs", ""), limit=24)
        if reserve_source == working_source:
            reserve_list = [g for g in reserve.split() if g not in working]
            reserve = " ".join(reserve_list[-12:]) if reserve_list else reserve
        return chosen, descriptions, working, reserve

    def _pick_labeled(self, pool_key: str, locked: Optional[str] = None) -> Tuple[str, str]:
        pool: Dict[str, Any] = self.pools.get(pool_key, {})
        if not pool:
            return "none", ""
        if locked:
            if locked not in pool:
                raise ValueError(
                    f"Unknown {pool_key[:-1]} '{locked}'. "
                    f"Available: {', '.join(sorted(pool))}"
                )
            chosen = locked
        else:
            chosen = self.rng.choice(list(pool.keys()))
        return chosen, localized(pool[chosen], self.language, chosen)

    def _constraint_table(self) -> str:
        constraints: Dict[str, Any] = self.pools.get("constraints", {})
        lines = []
        for index, (key, entry) in enumerate(constraints.items(), start=1):
            lines.append(f"  {index:2d}. [{key}] {localized(entry, self.language, key)}")
        return "\n".join(lines)

    def _actor_sigil(self, actor_index: int, working: str) -> str:
        glyphs = [g for g in working.split() if g]
        if not glyphs:
            return "*"
        return glyphs[actor_index % len(glyphs)]

    def _swatch(self, colors: Sequence[Color]) -> str:
        blocks = "".join(ansi_wrap(color, "████") for color in colors[:8])
        return blocks

    def _labels(self) -> Dict[str, str]:
        return self.pools.get("labels", {}).get(self.language) or self.pools.get("labels", {}).get("en") or {}

    def _seed_emission(
        self,
        composition_id: str,
        colors: Sequence[Color],
        glyphs: str,
        room: str,
        emission_id: str,
        service: str,
        page: str,
        constraint_id: str,
    ) -> str:
        labels = self._labels()
        palette = list(colors) or [250]
        glyph_list = [g for g in glyphs if not g.isspace()] or ["·"]
        bg_only = constraint_id == "bg_colors_only"
        width = 40 if composition_id == "teletext_page" else 56
        if constraint_id == "width_le_48":
            width = min(width, 48)

        generators = {
            "scattered_constellation": self._gen_constellation,
            "diagonal_cascade": self._gen_diagonal,
            "column_rain": self._gen_columns,
            "concentric": self._gen_concentric,
            "catalog_card": self._gen_catalog,
            "spectrogram": self._gen_spectrogram,
            "geological_cut": self._gen_strata,
            "score": self._gen_score,
            "map_with_legend": self._gen_map,
            "spiral": self._gen_spiral,
            "horizon_band": self._gen_horizon,
            "checker_bleed": self._gen_checker,
            "teletext_page": self._gen_teletext,
        }
        generator = generators.get(composition_id, self._gen_constellation)
        body = generator(
            palette=palette,
            glyphs=glyph_list,
            width=width,
            bg_only=bg_only,
            room=room,
            emission_id=emission_id,
            service=service,
            page=page,
            labels=labels,
        )
        header = (
            f"{labels.get('opening', 'opening')} {emission_id} · {room}"
        )
        note = labels.get("note", "note")
        reflection = labels.get("reflection", "reverberation")
        footer = (
            f"{ansi_wrap(palette[-1], note + ': ' + composition_id)}\n"
            f"{ansi_wrap(palette[0], reflection + ': ' + room.lower())}"
        )
        return f"{header}\n\n{body}\n{footer}"

    def _paint(self, color: Color, text: str, bg_only: bool) -> str:
        if bg_only:
            padded = text if text.strip() else " "
            return ansi_wrap(color, padded, background=True)
        return ansi_wrap(color, text)

    def _gen_constellation(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        rows = []
        height = 8
        occupied = set()
        n_marks = 12
        while len(occupied) < n_marks:
            occupied.add((self.rng.randint(0, height - 1), self.rng.randint(0, width - 1)))
        for y in range(height):
            cells = []
            for x in range(width):
                if (y, x) in occupied:
                    glyph = glyphs[(x * 3 + y) % len(glyphs)]
                    color = palette[(x + y) % len(palette)]
                    cells.append(self._paint(color, glyph, bg_only))
                else:
                    cells.append(" ")
            rows.append("".join(cells).rstrip())
        return "\n".join(rows)

    def _gen_diagonal(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        rows = []
        for y in range(9):
            cells = []
            for x in range(width):
                dist = abs(x - y * 3)
                if dist < 2 + y // 2:
                    glyph = glyphs[(x + y) % len(glyphs)]
                    color = palette[min(y, len(palette) - 1)]
                    cells.append(self._paint(color, glyph, bg_only))
                else:
                    cells.append(" ")
            rows.append("".join(cells).rstrip())
        return "\n".join(rows)

    def _gen_columns(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        cols = list(range(2, width - 2, 5))
        height = 9
        rows = []
        for y in range(height):
            cells = [" "] * width
            for index, x in enumerate(cols):
                drop = (y + index * 2) % (height + 2)
                if drop < height - 1:
                    glyph = glyphs[index % len(glyphs)]
                    color = palette[index % len(palette)]
                    cells[x] = self._paint(color, glyph, bg_only)
                    if x + 1 < width and self.rng.random() < 0.35:
                        cells[x + 1] = self._paint(color, glyphs[(index + 1) % len(glyphs)], bg_only)
            rows.append("".join(cells).rstrip())
        return "\n".join(rows)

    def _gen_concentric(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        height = 9
        cx, cy = width // 2, height // 2
        rows = []
        for y in range(height):
            cells = []
            for x in range(width):
                dx = (x - cx) / 2.0
                dy = y - cy
                ring = int(math.hypot(dx, dy))
                if ring % 2 == 0 and ring < 7:
                    glyph = glyphs[ring % len(glyphs)]
                    color = palette[ring % len(palette)]
                    cells.append(self._paint(color, glyph, bg_only))
                else:
                    cells.append(" ")
            rows.append("".join(cells).rstrip())
        return "\n".join(rows)

    def _gen_catalog(self, **kw: Any) -> str:
        glyphs, palette, bg_only = kw["glyphs"], kw["palette"], kw["bg_only"]
        labels = kw["labels"]
        figure = " ".join(glyphs[i % len(glyphs)] for i in range(11))
        line = self._paint(palette[len(palette) // 2], figure, bg_only)
        return "\n".join([
            self._paint(palette[0], f"{labels.get('locus', 'locus')}: {kw['room']}", bg_only),
            self._paint(palette[min(1, len(palette) - 1)], f"{labels.get('emission', 'emission')} {kw['emission_id']}", bg_only),
            "",
            f"    {line}",
            "",
            self._paint(palette[-1], f"{labels.get('handling', 'handling')}: dry / unfixed", bg_only),
        ])

    def _gen_spectrogram(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        rows = []
        for y, color in enumerate(palette[:8] or palette):
            density = 0.15 + 0.7 * (math.sin(y * 0.9 + 0.4) * 0.5 + 0.5)
            cells = []
            for x in range(width):
                if self.rng.random() < density:
                    cells.append(self._paint(color, glyphs[x % len(glyphs)], bg_only))
                else:
                    cells.append(self._paint(color, "·", bg_only) if not bg_only else " ")
            rows.append("".join(cells))
        return "\n".join(rows)

    def _gen_strata(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        rows = []
        for index, color in enumerate(palette[:7] or palette):
            glyph = glyphs[index % len(glyphs)]
            thickness = 1 + (index % 3)
            band = self._paint(color, glyph * width, bg_only)
            rows.extend([band] * thickness)
        return "\n".join(rows)

    def _gen_score(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        rows = []
        for y in range(7):
            cells = []
            color = palette[y % len(palette)]
            for x in range(width):
                if x % 6 == 0:
                    cells.append(self._paint(color, glyphs[(x // 6 + y) % len(glyphs)], bg_only))
                else:
                    cells.append(self._paint(color, "·", bg_only) if y in (0, 3, 6) else " ")
            rows.append("".join(cells).rstrip())
        return "\n".join(rows)

    def _gen_map(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        height = 7
        field = []
        used = []
        for y in range(height):
            cells = []
            for x in range(width - 14):
                if self.rng.random() < 0.12:
                    g = glyphs[(x + y) % len(glyphs)]
                    c = palette[(x + y) % len(palette)]
                    cells.append(self._paint(c, g, bg_only))
                    if len(used) < 3 and g not in used:
                        used.append(g)
                else:
                    cells.append(" ")
            field.append("".join(cells).rstrip())
        legend_items = used or glyphs[:3]
        legend = "  ".join(
            f"{self._paint(palette[i % len(palette)], g, bg_only)} {i + 1}"
            for i, g in enumerate(legend_items)
        )
        return "\n".join(field + ["", legend])

    def _gen_spiral(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        height = 9
        grid = [[" "] * width for _ in range(height)]
        x, y = width // 2, height // 2
        dx, dy = 1, 0
        steps = 1
        index = 0
        while 0 <= x < width and 0 <= y < height and index < width * height:
            glyph = glyphs[index % len(glyphs)]
            color = palette[index % len(palette)]
            grid[y][x] = self._paint(color, glyph, bg_only)
            index += 1
            nx, ny = x + dx, y + dy
            # turn when the next cell is empty and we finished a leg
            if index == steps or not (0 <= nx < width and 0 <= ny < height) or grid[ny][nx] != " ":
                dx, dy = -dy, dx
                if dy == 0:
                    steps += 1
            x += dx
            y += dy
            if index > 80:
                break
        return "\n".join("".join(row).rstrip() for row in grid)

    def _gen_horizon(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        sky = palette[0]
        ground = palette[-1]
        join = palette[len(palette) // 2]
        rows = []
        for y in range(4):
            rows.append(self._paint(sky, glyphs[y % len(glyphs)] * width, bg_only))
        event = list(" " * width)
        event_at = width // 3
        event[event_at] = self._paint(join, glyphs[0], bg_only)
        event[event_at + 1] = self._paint(join, glyphs[min(1, len(glyphs) - 1)], bg_only)
        rows.append("".join(event))
        for y in range(3):
            rows.append(self._paint(ground, glyphs[-(y + 1) % len(glyphs)] * width, bg_only))
        return "\n".join(rows)

    def _gen_checker(self, **kw: Any) -> str:
        width, glyphs, palette, bg_only = kw["width"], kw["glyphs"], kw["palette"], kw["bg_only"]
        rows = []
        cell = 3
        for y in range(8):
            cells = []
            for x in range(width):
                parity = ((x // cell) + (y // 2)) % 2
                color = palette[parity % len(palette)]
                if self.rng.random() < 0.08:
                    color = palette[(parity + 2) % len(palette)]
                glyph = glyphs[(x + y + parity) % len(glyphs)]
                cells.append(self._paint(color, glyph, bg_only))
            rows.append("".join(cells))
        return "\n".join(rows)

    def _gen_teletext(self, **kw: Any) -> str:
        glyphs, palette, bg_only = kw["glyphs"], kw["palette"], kw["bg_only"]
        service = kw["service"]
        page = kw["page"]
        width = 40
        header_color = palette[0]
        body_color = palette[min(2, len(palette) - 1)]
        footer_color = palette[-1]
        header_text = f"{service:<24}{page:>16}"[:width]
        header = self._paint(header_color, header_text, True if not bg_only else bg_only)
        rows = [header]
        for y in range(8):
            cells = []
            for x in range(width):
                glyph = glyphs[(x * 2 + y) % len(glyphs)]
                color = palette[(x // 8 + y) % len(palette)]
                cells.append(self._paint(color, glyph, bg_only))
            rows.append("".join(cells))
        footer = self._paint(footer_color, f"{page}  HOLD  REVEAL  MIX"[ :width].ljust(width), True if not bg_only else bg_only)
        rows.append(footer)
        return "\n".join(rows)


def format_catalog(catalog: Dict[str, List[str]]) -> str:
    """Pretty-print the aesthetic catalog for CLI listing."""
    lines = ["", "=" * 70, "AESTHETIC POOLS", "=" * 70]
    titles = {
        "palettes": "Palettes",
        "palette_groups": "Palette groups",
        "charsets": "Glyph families",
        "charset_groups": "Charset groups",
        "compositions": "Compositions",
        "constraints": "Constraints",
        "themes": "Themes",
        "rooms": "Rooms",
    }
    for key, title in titles.items():
        items = catalog.get(key, [])
        lines.append(f"\n  {title} ({len(items)})")
        wrapped = ", ".join(items)
        lines.append(f"    {wrapped}")
    lines.append("\n" + "=" * 70)
    lines.append("Use: --seed N --palette NAME --charset NAME --composition NAME")
    lines.append("=" * 70 + "\n")
    return "\n".join(lines)

# Template Source Files

This directory contains JSON source templates that are compiled to JSONL format at startup. The JSON format is designed for easy editing with proper multi-line support.

## Directory Structure

```
templates_src/
  galleries/       # ANSI art gallery templates (including flux galleries with sampled materials)
  scenarios/       # Dialogue scenario templates
  dialogues/       # Structured discussion templates
  creative/        # Creative writing templates
  cli/             # World interface templates
  introspective/   # Explorer/kernel environments (distinct from --mode introspective)
  hyperstition/    # Fiction-engine / archive / numogram / egregore environments
```

## JSON Template Format

### Basic Structure

```json
{
  "metadata": {
    "name": "Template Display Name",
    "category": "galleries",
    "description": "Optional description of this template"
  },
  "actors": [
    {
      "system_prompt": [
        "First line of system prompt.",
        "",
        "Second paragraph starts after empty line.",
        "More instructions here..."
      ],
      "context": [
        {
          "role": "user",
          "content": [
            "Initial user message.",
            "Can span multiple lines."
          ]
        },
        {
          "role": "assistant", 
          "content": [
            "Initial assistant response."
          ]
        }
      ]
    },
    {
      "system_prompt": ["System prompt for actor 2..."],
      "context": []
    }
  ]
}
```

### Field Descriptions

#### metadata (optional)
- `name`: Human-readable template name
- `category`: Template category (galleries, scenarios, etc.)
- `description`: Brief description of the template's purpose

#### actors (required)
Array of actor configurations. Each actor represents one participant in the conversation.

#### Actor Fields

- `system_prompt` (required): The system prompt for this actor. Can be:
  - A list of strings (joined with newlines)
  - A single string

- `context` (optional): Initial conversation context. Array of messages with:
  - `role`: Either "user" or "assistant"
  - `content`: Message content (list of strings or single string)

### Multi-line Content

Use arrays for multi-line content:

```json
{
  "system_prompt": [
    "Line 1",
    "Line 2",
    "",
    "Line 4 (after blank line)"
  ]
}
```

This compiles to: `"Line 1\nLine 2\n\nLine 4 (after blank line)"`

### Template Variables

Templates support the following variables (resolved at runtime). Substitution is key-based and leaves unknown `{braces}` intact, so ASCII art does not explode `str.format`.

Actor names:

- `{lm1_company}`, `{lm2_company}`: Provider company names
- `{lm1_actor}`, `{lm2_actor}`: Actor display names

### Aesthetic sampling

Optional top-level (or per-actor) `aesthetics` block is copied into each compiled JSONL line and sampled at load time:

```json
{
  "aesthetics": {
    "scope": "shared",
    "palette_group": "dark",
    "charset_group": "dead_scripts",
    "n_charsets": 2,
    "emit_seed": true,
    "allow_truecolor": false,
    "lock": {
      "palette": "teletext_8",
      "composition": "teletext_page"
    }
  }
}
```

- `scope`: `shared` (both actors, default) or `per_actor` (independent draws from the same seed)
- Groups live in `backrooms/templates/aesthetic_pools.json`
- CLI: `--seed`, `--palette`, `--charset`, `--composition`, `--list-aesthetics`
- The seed is stored in the session log (`metadata.aesthetics` and a `aesthetics` event) so a run can be replayed

Placeholders filled by the sampler:

- `{palette_name}`, `{palette_swatch}`, `{palette_escapes}`
- `{charset_names}`, `{glyphs}`, `{reserve_glyphs}`
- `{composition}`, `{composition_id}`, `{constraint}`, `{constraint_id}`, `{constraint_table}`
- `{avoid}`, `{emission_id}`, `{seed_emission}`
- `{theme}`, `{theme_id}`, `{year}`, `{room}`, `{room_id}`, `{service}`, `{page}`, `{seed}`, `{actor_sigil}`

### Language Variants

For localized templates, use language suffixes:

- `color_gallery.json` - English (default)
- `color_gallery_es.json` - Spanish

Both compile to their respective `.jsonl` files in the `templates/` directory.

## Compilation

Templates are automatically compiled when running `backrooms.py`. The compiler:

1. Checks if JSON source is newer than JSONL output
2. Only recompiles changed templates
3. Preserves directory structure

To force recompilation, delete the JSONL file or touch the JSON source.

### Manual Compilation

```python
from backrooms.templates.compiler import TemplateCompiler

compiler = TemplateCompiler(verbose=True)
compiler.compile_all("templates_src", "templates")
```

## Migration from JSONL

Existing JSONL templates in `templates/` continue to work. To migrate:

1. Create the JSON version in `templates_src/`
2. The compiler will generate the JSONL in `templates/`
3. Delete the old manual JSONL once verified

## Examples

See the example templates in this directory for reference implementations:

- `galleries/color_gallery.json` - ANSI art gallery (fixed materials)
- `galleries/flux_gallery.json` - same idea, materials redrawn every opening
- `introspective/self_os.json` - explorer + fictional kernel
- `hyperstition/fiction_engine.json` - rumours that become furniture
- `scenarios/free_scenario.json` - Free-form scenario
- `dialogues/ethics.json` - Structured dialogue

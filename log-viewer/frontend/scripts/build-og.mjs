#!/usr/bin/env node
// Share images (Open Graph), one per session plus one for the home page.
// Reads the dataset written by build-data.mjs and writes 1200×630 PNGs to static/og/:
//   static/og/<id>.png      record label, models, date, turns and a crop of the session's ASCII art
//   static/og/home.png      the site card
// Unchanged images are skipped (static/og/.manifest.json keeps a hash of what each was drawn from).

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import satori from 'satori';
import { Resvg } from '@resvg/resvg-js';
import { baseRecordLabel, formatModelPair } from '../src/lib/labels.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const INDEX_PATH = path.join(ROOT, 'src/lib/data/index.json');
const SESSIONS_DIR = path.join(ROOT, 'static/data/s');
const OUT_DIR = path.join(ROOT, 'static/og');
const MANIFEST = path.join(OUT_DIR, '.manifest.json');
// Any edit to this script or to the shared labels redraws every image.
const DESIGN = crypto
	.createHash('sha1')
	.update(fs.readFileSync(fileURLToPath(import.meta.url)))
	.update(fs.readFileSync(path.join(ROOT, 'src/lib/labels.js')))
	.digest('hex');

const W = 1200;
const H = 630;
const ART_COLS = 54;
const ART_ROWS = 17;

// Night palette (src/app.css).
const C = {
	bg: '#0d0c09',
	panel: '#14120d',
	line: '#2b2719',
	ink: '#ece3c4',
	dim: '#a79e80',
	faint: '#6e6750',
	lamp: '#e8cf6a'
};

const font = (pkg, file) => fs.readFileSync(path.join(ROOT, 'node_modules', pkg, 'files', file));
const FONTS = [
	{ name: 'Departure', data: font('@fontsource/departure-mono', 'departure-mono-latin-400-normal.woff'), weight: 400, style: 'normal' },
	{ name: 'Newsreader', data: font('@fontsource/newsreader', 'newsreader-latin-300-normal.woff'), weight: 300, style: 'normal' },
	{ name: 'Newsreader', data: font('@fontsource/newsreader', 'newsreader-latin-300-italic.woff'), weight: 300, style: 'italic' },
	{ name: 'JetBrains', data: font('@fontsource/jetbrains-mono', 'jetbrains-mono-latin-400-normal.woff'), weight: 400, style: 'normal' }
];

// --- ASCII art crop -------------------------------------------------------------------------------

const ANSI = /\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*(?:\x07|\x1b\\)/g;
const ART_CHAR = /[─-▟■-◿⠀-⣿#@%*+=|\\/_<>^~]/g;
const BLOCK_CHAR = /[─-▟⠀-⣿]/;

function cleanLines(text) {
	return text
		.replace(ANSI, '')
		.replace(/\t/g, '    ')
		.split('\n')
		.map((l) => l.replace(/[\u0000-\u001f\u007f]/g, '').replace(/\s+$/, ''))
		.filter((l) => !/^```/.test(l));
}

function lineScore(line) {
	const art = (line.match(ART_CHAR) || []).length;
	if (!art) return 0;
	return art * (BLOCK_CHAR.test(line) ? 2 : 1);
}

/** The densest window of ART_ROWS lines across the transcript, or null if there is no art. */
function pickArt(session) {
	let best = null;
	for (const turn of session.turns) {
		const lines = cleanLines(turn.content);
		const scores = lines.map(lineScore);
		for (let i = 0; i < lines.length; i++) {
			let score = 0;
			for (let j = i; j < Math.min(lines.length, i + ART_ROWS); j++) score += scores[j];
			if (scores[i] > 0 && (!best || score > best.score)) best = { score, lines: lines.slice(i, i + ART_ROWS) };
		}
	}
	if (!best || best.score < 40) return null;
	// Shift left past shared indentation, then crop to the panel.
	const indent = Math.min(...best.lines.filter((l) => l.trim()).map((l) => l.match(/^ */)[0].length));
	return best.lines.map((l) => [...l.slice(indent)].slice(0, ART_COLS).join(''));
}

/** Fallback for sessions without art: the opening lines of the first turn, wrapped to the panel. */
function pickOpening(session) {
	const out = [];
	for (const turn of session.turns) {
		for (const raw of cleanLines(turn.content)) {
			const line = raw.trim();
			if (!line) {
				if (out.length && out.at(-1) !== '') out.push('');
				continue;
			}
			let rest = line;
			while (rest.length > ART_COLS) {
				const cut = rest.lastIndexOf(' ', ART_COLS);
				out.push(rest.slice(0, cut > 20 ? cut : ART_COLS));
				rest = rest.slice(cut > 20 ? cut + 1 : ART_COLS);
			}
			out.push(rest);
			if (out.length >= ART_ROWS) return out.slice(0, ART_ROWS);
		}
		if (out.length) return out;
	}
	return out.length ? out : null;
}

// --- Layout ---------------------------------------------------------------------------------------

const h = (type, style, ...children) => ({
	type,
	props: { style: { display: 'flex', boxSizing: 'border-box', ...style }, children: children.flat().filter((c) => c !== null && c !== false) }
});

function artPanel(lines, color = C.lamp) {
	return h(
		'div',
		{ flexDirection: 'column', flexShrink: 0, width: 560, height: 470, padding: '26px 28px', background: C.panel, border: `1px solid ${C.line}`, overflow: 'hidden' },
		lines.map((l) =>
			h('div', { height: 24, fontFamily: 'JetBrains', fontSize: 15.5, lineHeight: '24px', color, whiteSpace: 'pre' }, l || ' ')
		)
	);
}

function brand(right) {
	return h(
		'div',
		{ alignItems: 'center', justifyContent: 'space-between', width: '100%', fontFamily: 'Departure', fontSize: 20, color: C.dim },
		h(
			'div',
			{ alignItems: 'center', gap: 14 },
			h('div', { width: 30, height: 30, background: C.lamp, color: C.bg, alignItems: 'center', justifyContent: 'center', fontSize: 22 }, '▚'),
			h('div', { fontFamily: 'Newsreader', fontStyle: 'italic', fontSize: 30, color: C.ink }, 'The Universal Backrooms')
		),
		h('div', {}, right)
	);
}

function sessionCard(s, no, art, opening) {
	const meta = [formatModelPair(s.models), (s.start || '').slice(0, 10), `${s.turns} turns`].filter(Boolean);
	const label = baseRecordLabel(s);
	return h(
		'div',
		{ flexDirection: 'column', width: W, height: H, padding: '44px 56px', background: C.bg, justifyContent: 'space-between' },
		brand(`№ ${no}${s.featured ? '  ★ featured' : ''}`),
		h(
			'div',
			{ alignItems: 'flex-end', justifyContent: 'space-between', gap: 40 },
			h(
				'div',
				{ flexDirection: 'column', flex: 1, minWidth: 0, gap: 22, paddingBottom: 6 },
				h('div', { fontFamily: 'Departure', fontSize: 20, color: C.bg, background: C.lamp, padding: '2px 8px', alignSelf: 'flex-start' }, 'record'),
				h(
					'div',
					{ fontFamily: 'Newsreader', fontStyle: 'italic', fontSize: label.length > 22 ? 58 : 72, lineHeight: 1.02, color: C.ink, letterSpacing: '-0.02em' },
					label
				),
				h(
					'div',
					{ flexDirection: 'column', gap: 8, fontFamily: 'Departure', fontSize: 22, color: C.dim, borderTop: `1px solid ${C.line}`, paddingTop: 16 },
					meta.map((m) => h('div', {}, m))
				)
			),
			art ? artPanel(art) : opening ? artPanel(opening, C.dim) : null
		)
	);
}

function homeCard(index) {
	// A dithered field in the spirit of the site's background, drawn with the same ramp.
	const RAMP = ' .:-=+*#%@';
	const lines = [];
	for (let y = 0; y < ART_ROWS; y++) {
		let row = '';
		for (let x = 0; x < ART_COLS; x++) {
			const v = 0.5 + 0.28 * Math.sin(x * 0.19 + y * 0.31) + 0.22 * Math.sin(x * 0.07 - y * 0.43 + 1.3) - 0.18 * Math.cos(x * 0.33 + y * 0.12);
			const bayer = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5][(y % 4) * 4 + (x % 4)] / 16 - 0.5;
			row += RAMP[Math.max(0, Math.min(RAMP.length - 1, Math.floor((v - 0.25) * 12 + bayer)))];
		}
		lines.push(row);
	}
	const { stats } = index;
	return h(
		'div',
		{ flexDirection: 'column', width: W, height: H, padding: '44px 56px', background: C.bg, justifyContent: 'space-between' },
		brand('archive'),
		h(
			'div',
			{ alignItems: 'flex-end', justifyContent: 'space-between', gap: 40 },
			h(
				'div',
				{ flexDirection: 'column', flex: 1, minWidth: 0, gap: 26, paddingBottom: 6 },
				h(
					'div',
					{ flexDirection: 'column', fontFamily: 'Newsreader', fontSize: 76, lineHeight: 0.98, color: C.ink, letterSpacing: '-0.03em' },
					h('div', {}, 'The Universal'),
					h('div', { fontStyle: 'italic' }, 'Backrooms')
				),
				h('div', { fontFamily: 'Newsreader', fontSize: 27, lineHeight: 1.35, color: C.dim }, 'Two language models, one terminal, nobody else in the room.'),
				h(
					'div',
					{ gap: 26, fontFamily: 'Departure', fontSize: 22, color: C.dim, borderTop: `1px solid ${C.line}`, paddingTop: 16 },
					h('div', {}, `${stats.sessions} sessions`),
					h('div', {}, `${stats.turns.toLocaleString('en-US')} turns`)
				)
			),
			artPanel(lines)
		)
	);
}

// --- Rendering ------------------------------------------------------------------------------------

/** Characters no bundled font has are blanked rather than drawn as boxes. */
async function render(tree, blank = new Set()) {
	const missing = new Set();
	const scrub = (node) => {
		if (typeof node === 'string') return [...node].map((ch) => (blank.has(ch) ? ' ' : ch)).join('');
		return { ...node, props: { ...node.props, children: node.props.children.map(scrub) } };
	};
	const svg = await satori(scrub(tree), {
		width: W,
		height: H,
		fonts: FONTS,
		loadAdditionalAsset: async (_code, segment) => {
			for (const ch of segment) missing.add(ch);
			return [];
		}
	});
	if (missing.size && !blank.size) return render(tree, missing);
	return new Resvg(svg, { fitTo: { mode: 'width', value: W } }).render().asPng();
}

async function main() {
	const index = JSON.parse(fs.readFileSync(INDEX_PATH, 'utf-8'));
	fs.mkdirSync(OUT_DIR, { recursive: true });
	const before = fs.existsSync(MANIFEST) ? JSON.parse(fs.readFileSync(MANIFEST, 'utf-8')) : {};
	const after = {};
	let drawn = 0;
	const started = Date.now();

	const jobs = [['home', () => homeCard(index), JSON.stringify(index.stats)]];
	const pad = String(index.sessions.length).length;
	index.sessions.forEach((summary, i) => {
		const no = String(index.sessions.length - i).padStart(pad, '0');
		const session = JSON.parse(fs.readFileSync(path.join(SESSIONS_DIR, `${summary.id}.json`), 'utf-8'));
		const art = pickArt(session);
		const opening = art ? null : pickOpening(session);
		jobs.push([summary.id, () => sessionCard(summary, no, art, opening), JSON.stringify([summary, no, art, opening])]);
	});

	for (const [name, build, source] of jobs) {
		const hash = crypto.createHash('sha1').update(`${DESIGN}\n${source}`).digest('hex');
		const file = path.join(OUT_DIR, `${name}.png`);
		after[name] = hash;
		if (before[name] === hash && fs.existsSync(file)) continue;
		fs.writeFileSync(file, await render(build()));
		drawn++;
	}

	// Drop images of sessions no longer published.
	for (const f of fs.readdirSync(OUT_DIR)) {
		if (f.endsWith('.png') && !(f.slice(0, -4) in after)) fs.rmSync(path.join(OUT_DIR, f));
	}
	fs.writeFileSync(MANIFEST, JSON.stringify(after));
	console.log(`[build-og] ${drawn} drawn, ${jobs.length - drawn} unchanged, ${((Date.now() - started) / 1000).toFixed(1)}s`);
}

main();

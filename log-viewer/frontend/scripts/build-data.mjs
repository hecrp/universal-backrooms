#!/usr/bin/env node
// Reads BackroomsLogs/**/*.json and emits the static dataset consumed by the site:
//   src/lib/data/index.json     session list, stats and facets (bundled once)
//   static/data/s/<id>.json     one file per session (turns + events)
//   static/data/search.json     word → [session.turn] index for full-text search, loaded on demand

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');
const LOGS_PATH = path.resolve(root, process.env.LOGS_PATH || '../../BackroomsLogs');
const OUT_DIR = path.join(root, 'static', 'data');
const INDEX_PATH = path.join(root, 'src', 'lib', 'data', 'index.json');
const EXCLUDE_PATH = path.join(root, 'exclude.json');
// curation.json from the manual curation tool (../../curation). Sessions marked "discarded" are left
// out and "featured" ones are flagged; a session with no entry is "ok" and published.
// The site's `npm run data` always sets it, so the public build never ships a discarded session.
// Unset (as in the curation tool's own copy of this script), every session is kept.
const CURATION_PATH = process.env.CURATION_FILE ? path.resolve(root, process.env.CURATION_FILE) : null;

// Sessions from October 2025 recorded only the engine's bare alias. Resolved with the repo's config.json,
// which maps opus → claude-opus-4-1, sonnet → claude-sonnet-4-5 and haiku → claude-3-5-haiku.
const MODEL_ALIASES = { opus: 'opus41', sonnet: 'sonnet45', haiku: 'haiku35' };
const canonicalModel = (m) => (m && MODEL_ALIASES[m]) || m;

// Search tokens: lowercase, accents folded, ASCII letters and digits, 3 to 24 characters.
// The client (src/lib/search.js) normalises queries the same way.
const ANSI_ALL = /\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*(?:\x07|\x1b\\)/g;
function searchTokens(text) {
	const plain = text.replace(ANSI_ALL, ' ').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
	return new Set(plain.match(/[a-z0-9]{3,24}/g) || []);
}

const SECRET_PATTERNS = [
	/sk-ant-[A-Za-z0-9_-]{20,}/,
	/\bsk-(?:proj-)?[A-Za-z0-9]{32,}/,
	/\bhf_[A-Za-z0-9]{30,}/,
	/\bAKIA[0-9A-Z]{16}\b/,
	/\bgh[pousr]_[A-Za-z0-9]{36,}/,
	/\bxox[baprs]-[A-Za-z0-9-]{10,}/
];

function walk(dir) {
	const out = [];
	for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
		const full = path.join(dir, entry.name);
		if (entry.isDirectory()) out.push(...walk(full));
		else if (entry.name.endsWith('.json')) out.push(full);
	}
	return out;
}

function toNumber(value) {
	if (value === null || value === undefined || value === '') return null;
	const n = Number(value);
	return Number.isFinite(n) ? n : null;
}

function parseTokens(raw) {
	if (!raw) return null;
	let obj = raw;
	if (typeof raw === 'string') {
		try {
			obj = JSON.parse(raw.replace(/'/g, '"'));
		} catch {
			return null;
		}
	}
	const input = toNumber(obj.input);
	const output = toNumber(obj.output);
	const total = toNumber(obj.total) ?? ((input ?? 0) + (output ?? 0) || null);
	return total ? { input, output, total } : null;
}

function normalizeAnsi(text) {
	if (typeof text !== 'string') return '';
	return text
		.replace(/\r\n/g, '\n')
		.replace(/(?<!\x1b)\[(\d{1,3}(?:;\d{1,3})*)m/g, '\x1b[$1m');
}

const DATE_SEGMENT = /^\d{2,4}$/;

function deriveCategory(file, template) {
	const rel = path.relative(LOGS_PATH, file).split(path.sep);
	const dirs = rel.slice(0, -1).filter((d) => !DATE_SEGMENT.test(d) && !d.endsWith('.md'));
	if (dirs.length) return dirs[dirs.length - 1];
	if (template && template !== 'unknown') return template.split('/').pop();
	const parts = path.basename(file, '.json').split('_');
	const core = parts.slice(2).filter((p) => !/^\d+$/.test(p));
	return core.join('_') || 'uncategorized';
}

function quoted(raw, key) {
	const m = raw.match(new RegExp(`'${key}': '([^']*)'`));
	return m ? m[1] : null;
}

function normalizeEvent(e) {
	if (!e || e.type === 'session_start') return null;
	const ts = e.timestamp || null;

	if (e.type === 'aesthetics') {
		const actor = e.data?.actors?.[0] || {};
		const reason = [
			e.data?.seed != null ? `seed ${e.data.seed}` : null,
			actor.palette && `palette ${String(actor.palette).replace(/_/g, ' ')}`,
			actor.constraint && String(actor.constraint).replace(/_/g, ' '),
			actor.composition && String(actor.composition).replace(/_/g, ' '),
			actor.theme,
			actor.room && String(actor.room).replace(/_/g, ' ')
		]
			.filter(Boolean)
			.join(' · ');
		return reason ? { ts, kind: 'conditions', label: 'conditions', reason } : null;
	}

	if (e.type !== 'error') return null;

	const raw = String(e.data?.error_msg || e.data?.message || '');
	const code = raw.match(/Error code: (\d+)/)?.[1] || null;
	const message = quoted(raw, 'message') || raw;
	const actor = e.data?.details?.actor || null;
	const attempt = Number.isFinite(e.data?.details?.attempt) ? e.data.details.attempt : null;

	let kind = 'fault';
	let label = 'fault';
	let reason = message.replace(/\s+/g, ' ').slice(0, 180);

	if (/stop_reason=refusal|refused to respond/i.test(raw)) {
		kind = 'refusal';
		label = 'refused';
		reason = 'safety filter · stop_reason=refusal';
	} else if (/credit balance/i.test(raw)) {
		kind = 'rejected';
		label = 'rejected';
		reason = 'insufficient credit';
	} else if (/api key|authentication/i.test(raw) || e.data?.error_type === 'AuthenticationError') {
		kind = 'rejected';
		label = 'rejected';
		reason = 'invalid api key';
	} else if (/overload/i.test(raw)) {
		kind = 'unavailable';
		label = 'unavailable';
		reason = code ? `overloaded · http ${code}` : 'overloaded';
	} else if (/empty response/i.test(raw)) {
		kind = 'empty';
		label = 'empty';
		reason = 'no content returned';
	} else if (/not_found|model:/i.test(message)) {
		kind = 'rejected';
		label = 'rejected';
		const model = message.match(/model:\s*(\S+)/)?.[1];
		reason = model ? `unknown model · ${model}` : 'unknown model';
	} else if (/recursion limit/i.test(raw)) {
		reason = 'recursion limit reached';
	} else if (/unexpected keyword argument '([^']+)'/i.test(raw)) {
		reason = `runner · unexpected argument ${raw.match(/argument '([^']+)'/i)[1]}`;
	} else if (/bad escape/i.test(raw)) {
		reason = 'runner · malformed escape';
	} else if (/failed after (\d+) attempts/i.test(raw)) {
		reason = `gave up after ${raw.match(/(\d+) attempts/)[1]} attempts`;
	} else if (code) {
		const detail = message && message !== raw ? message.replace(/\s+/g, ' ').toLowerCase() : '';
		reason = `http ${code}${detail ? ` · ${detail}` : ''}`.slice(0, 180);
	}

	return { ts, kind, label, reason, actor, attempt };
}

function categoryGroup(category) {
	if (category.includes('gallery')) return 'galleries';
	if (category.includes('scenario')) return 'scenarios';
	if (category === 'cli') return 'cli';
	if (category === 'letters' || category === 'fugue' || category === 'introspective') return 'creative';
	return 'other';
}

function resolveModels(content) {
	const declared = Array.isArray(content.metadata?.models) ? content.metadata.models.filter(Boolean) : [];
	if (declared.length) return declared;
	const fromTurns = [];
	const actors = new Set();
	for (const turn of content.conversation || []) {
		if (!turn?.model) continue;
		actors.add(turn.actor);
		if (!fromTurns.includes(turn.model)) fromTurns.push(turn.model);
	}
	// Same model on both sides: keep one entry per actor, so it reads "sonnet 4.5 ×2" like newer logs.
	if (fromTurns.length === 1 && actors.size > 1) return [fromTurns[0], fromTurns[0]];
	return fromTurns;
}

function assertNoSecrets(id, text) {
	for (const pattern of SECRET_PATTERNS) {
		const match = text.match(pattern);
		if (match) {
			throw new Error(`Possible secret in session "${id}": ${match[0].slice(0, 12)}… (pattern ${pattern})`);
		}
	}
}

function loadCuration() {
	const out = { discarded: new Set(), featured: new Set() };
	if (!CURATION_PATH) return out;
	if (!fs.existsSync(CURATION_PATH)) {
		console.error(`[build-data] CURATION_FILE not found: ${CURATION_PATH}`);
		process.exit(1);
	}
	const data = JSON.parse(fs.readFileSync(CURATION_PATH, 'utf-8'));
	for (const [id, entry] of Object.entries(data.sessions || {})) {
		if (entry.status === 'discarded') out.discarded.add(id);
		else if (entry.status === 'featured') out.featured.add(id);
	}
	return out;
}

function main() {
	if (!fs.existsSync(LOGS_PATH)) {
		console.error(`[build-data] Logs path not found: ${LOGS_PATH}`);
		process.exit(1);
	}

	const exclude = new Set(fs.existsSync(EXCLUDE_PATH) ? JSON.parse(fs.readFileSync(EXCLUDE_PATH, 'utf-8')) : []);
	const curation = loadCuration();
	for (const id of curation.discarded) exclude.add(id);

	fs.rmSync(OUT_DIR, { recursive: true, force: true });
	fs.mkdirSync(path.join(OUT_DIR, 's'), { recursive: true });

	const sessions = [];
	const turnTokens = new Map();
	const seen = new Set();
	let skipped = 0;

	for (const file of walk(LOGS_PATH).sort()) {
		let content;
		try {
			content = JSON.parse(fs.readFileSync(file, 'utf-8'));
		} catch (err) {
			console.warn(`[build-data] Skipping unreadable ${file}: ${err.message}`);
			skipped++;
			continue;
		}
		if (!Array.isArray(content?.conversation) || content.conversation.length === 0) {
			skipped++;
			continue;
		}

		const id = path.basename(file, '.json');
		if (exclude.has(id)) continue;
		if (seen.has(id)) {
			console.warn(`[build-data] Duplicate id ${id}, skipping ${file}`);
			continue;
		}
		seen.add(id);

		const meta = content.metadata || {};
		const turns = content.conversation.map((t, i) => ({
			n: toNumber(t.turn) ?? i,
			actor: t.actor || 'unknown',
			model: canonicalModel(t.model) || null,
			ts: t.timestamp || null,
			tokens: parseTokens(t.tokens),
			latency: toNumber(t.latency_ms),
			content: normalizeAnsi(t.content)
		}));
		const events = (content.events || []).map(normalizeEvent).filter(Boolean);

		const text = turns.map((t) => t.content).join('\n') + events.map((e) => e.reason).join('\n');
		assertNoSecrets(id, text);

		const models = resolveModels(content).map(canonicalModel);
		const template = meta.template && meta.template !== 'unknown' ? meta.template : null;
		const category = deriveCategory(file, template);
		const totalTokens = turns.reduce((sum, t) => sum + (t.tokens?.total || 0), 0);
		const start = meta.start_time || turns[0]?.ts || null;

		const summary = {
			id,
			category,
			group: categoryGroup(category),
			models,
			start,
			duration: toNumber(meta.duration_seconds),
			turns: turns.length,
			tokens: totalTokens,
			refusals: events.filter((e) => e.kind === 'refusal').length,
			faults: events.filter((e) => e.kind !== 'conditions' && e.kind !== 'refusal').length,
			template,
			language: meta.language || 'en',
			featured: curation.featured.has(id)
		};
		sessions.push(summary);
		turnTokens.set(id, turns.map((t) => searchTokens(t.content)));

		fs.writeFileSync(path.join(OUT_DIR, 's', `${id}.json`), JSON.stringify({ ...summary, turns, events }));
	}

	sessions.sort((a, b) => String(b.start).localeCompare(String(a.start)));

	const count = (key) => {
		const map = new Map();
		for (const s of sessions) {
			for (const v of [].concat(s[key])) map.set(v, (map.get(v) || 0) + 1);
		}
		return [...map.entries()].sort((a, b) => b[1] - a[1]).map(([value, n]) => ({ value, n }));
	};
	const modelFacet = (() => {
		const map = new Map();
		for (const s of sessions) for (const m of new Set(s.models)) map.set(m, (map.get(m) || 0) + 1);
		return [...map.entries()].sort((a, b) => b[1] - a[1]).map(([value, n]) => ({ value, n }));
	})();

	const index = {
		generatedAt: new Date().toISOString(),
		stats: {
			sessions: sessions.length,
			turns: sessions.reduce((s, x) => s + x.turns, 0),
			tokens: sessions.reduce((s, x) => s + x.tokens, 0),
			categories: new Set(sessions.map((s) => s.category)).size,
			featured: sessions.filter((s) => s.featured).length
		},
		facets: { groups: count('group'), categories: count('category'), models: modelFacet },
		sessions
	};
	fs.mkdirSync(path.dirname(INDEX_PATH), { recursive: true });
	fs.writeFileSync(INDEX_PATH, JSON.stringify(index));

	// Postings are "<session>.<turn>" in base 36, session being its position in `ids`.
	const words = new Map();
	sessions.forEach((s, si) => {
		turnTokens.get(s.id).forEach((tokens, ti) => {
			for (const w of tokens) {
				if (!words.has(w)) words.set(w, []);
				words.get(w).push(`${si.toString(36)}.${ti.toString(36)}`);
			}
		});
	});
	const search = { v: 1, ids: sessions.map((s) => s.id), w: Object.fromEntries([...words].map(([w, p]) => [w, p.join(',')])) };
	fs.writeFileSync(path.join(OUT_DIR, 'search.json'), JSON.stringify(search));

	if (CURATION_PATH) {
		const missing = [...curation.featured].filter((id) => !seen.has(id));
		console.log(
			`[build-data] curation: ${curation.discarded.size} discarded, ${index.stats.featured} featured` +
				(missing.length ? `, WARNING ${missing.length} featured id(s) not found in logs: ${missing.join(', ')}` : '')
		);
	}
	console.log(
		`[build-data] ${sessions.length} sessions, ${index.stats.turns} turns, ${index.stats.categories} categories (${skipped} empty/invalid skipped), ${words.size} search words`
	);
}

main();

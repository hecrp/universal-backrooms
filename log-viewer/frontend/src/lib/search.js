// Full-text search over transcripts, backed by static/data/search.json (built by scripts/build-data.mjs).
// The index is ~0.5 MB gzipped, so it is fetched only when a query first needs it.

export const MIN_TERM = 3;
const MAX_EXPANSIONS = 400; // words a single prefix may expand to

/** Same folding as the build: lowercase, accents stripped, ASCII letters and digits. */
export function fold(text) {
	return text.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
}

/** Query terms usable against the text index (3+ characters after folding). */
export function textTerms(query) {
	return [...new Set(fold(query).match(/[a-z0-9]+/g) || [])].filter((t) => t.length >= MIN_TERM);
}

let loading = null;

export function loadIndex() {
	loading ??= fetch('/data/search.json')
		.then((r) => {
			if (!r.ok) throw new Error(`search index: HTTP ${r.status}`);
			return r.json();
		})
		.then((raw) => ({ ids: raw.ids, postings: raw.w, words: Object.keys(raw.w).sort() }))
		.catch((err) => {
			loading = null;
			throw err;
		});
	return loading;
}

function lowerBound(words, term) {
	let lo = 0;
	let hi = words.length;
	while (lo < hi) {
		const mid = (lo + hi) >>> 1;
		if (words[mid] < term) lo = mid + 1;
		else hi = mid;
	}
	return lo;
}

/** session index → Set of turn indexes containing a word that starts with `term`. */
function hitsFor(index, term) {
	const hits = new Map();
	let i = lowerBound(index.words, term);
	for (let n = 0; n < MAX_EXPANSIONS && i < index.words.length && index.words[i].startsWith(term); i++, n++) {
		for (const posting of index.postings[index.words[i]].split(',')) {
			const dot = posting.indexOf('.');
			const s = parseInt(posting.slice(0, dot), 36);
			const t = parseInt(posting.slice(dot + 1), 36);
			if (!hits.has(s)) hits.set(s, new Set());
			hits.get(s).add(t);
		}
	}
	return hits;
}

/**
 * Sessions whose transcript contains every term (as a word prefix).
 * @returns {Map<string, number>} session id → first turn (0-based) to open: one holding every term
 *   if there is one, else the earliest turn holding any of them.
 */
export function searchText(index, terms) {
	const out = new Map();
	if (!terms.length) return out;
	const perTerm = terms.map((t) => hitsFor(index, t));
	const [first, ...rest] = perTerm.sort((a, b) => a.size - b.size);
	for (const [s, turns] of first) {
		if (!rest.every((h) => h.has(s))) continue;
		const together = [...turns].filter((t) => rest.every((h) => h.get(s).has(t)));
		const anywhere = [...turns, ...rest.flatMap((h) => [...h.get(s)])];
		out.set(index.ids[s], Math.min(...(together.length ? together : anywhere)));
	}
	return out;
}

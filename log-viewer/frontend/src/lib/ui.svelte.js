import { browser } from '$app/environment';

const PREFS_KEY = 'backrooms:prefs';
// theme and lang: null follows the system / browser until the reader picks one.
const DEFAULT_PREFS = { wrap: false, fontSize: 13, fx: true, theme: null, lang: null };

function loadPrefs() {
	if (!browser) return { ...DEFAULT_PREFS };
	try {
		return { ...DEFAULT_PREFS, ...JSON.parse(localStorage.getItem(PREFS_KEY) || '{}') };
	} catch {
		return { ...DEFAULT_PREFS };
	}
}

export const prefs = $state(loadPrefs());

export const ui = $state({
	focus: false,
	drawer: false,
	shortcuts: false,
	query: '',
	group: null,
	category: null,
	model: null,
	featured: false,
	sort: 'date'
});

export const FONT_MIN = 10;
export const FONT_MAX = 20;

export function setFontSize(size) {
	prefs.fontSize = Math.min(FONT_MAX, Math.max(FONT_MIN, size));
}

const systemQuery = browser ? window.matchMedia('(prefers-color-scheme: light)') : null;
const system = $state({ theme: systemQuery?.matches ? 'day' : 'night' });
systemQuery?.addEventListener('change', (e) => (system.theme = e.matches ? 'day' : 'night'));

/** @returns {'day' | 'night'} */
export function currentTheme() {
	return prefs.theme ?? system.theme;
}

export function toggleTheme() {
	prefs.theme = currentTheme() === 'day' ? 'night' : 'day';
}

export function persistPrefs() {
	if (browser) localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
}

export function isTypingTarget(target) {
	if (!(target instanceof HTMLElement)) return false;
	return target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName);
}

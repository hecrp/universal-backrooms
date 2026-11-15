import { browser } from '$app/environment';

const PREFS_KEY = 'backrooms:prefs';
const DEFAULT_PREFS = { wrap: false, fontSize: 13, fx: true };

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
	sort: 'date'
});

export const FONT_MIN = 10;
export const FONT_MAX = 20;

export function setFontSize(size) {
	prefs.fontSize = Math.min(FONT_MAX, Math.max(FONT_MIN, size));
}

export function persistPrefs() {
	if (browser) localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
}

export function isTypingTarget(target) {
	if (!(target instanceof HTMLElement)) return false;
	return target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName);
}

import index from '$lib/data/index.json';
import { locale, t, localizeGroup, localizeCategory } from '$lib/i18n.svelte.js';

/** @typedef {typeof index.sessions[number]} SessionSummary */

export const sessions = index.sessions;
export const stats = index.stats;
export const facets = index.facets;

const byId = new Map(sessions.map((s, i) => [s.id, i]));

export function getSummary(id) {
	const i = byId.get(id);
	return i === undefined ? null : sessions[i];
}

export function neighbours(id) {
	const i = byId.get(id);
	if (i === undefined) return { prev: null, next: null };
	return { prev: sessions[i - 1] ?? null, next: sessions[i + 1] ?? null };
}

export function randomSession(excludeId) {
	if (sessions.length < 2) return sessions[0] ?? null;
	let pick;
	do pick = sessions[Math.floor(Math.random() * sessions.length)];
	while (pick.id === excludeId);
	return pick;
}

export const GROUP_LABELS = {
	cli: 'cli',
	galleries: 'gallery',
	scenarios: 'scenario',
	creative: 'letters',
	other: 'other'
};

const CATEGORY_NAMES = {
	loveconver_scenario: 'love',
	scenario_charexpanded: 'character',
	scenario_charexpanded_love: 'love, expanded',
	gallery_concise: 'concise',
	scenario: 'unspecified',
	gallery: 'unspecified'
};

const MODEL_NAMES = {
	opus45: 'opus 4.5',
	opus46: 'opus 4.6',
	opus47: 'opus 4.7',
	opus55: 'opus 5.5',
	sonnet45: 'sonnet 4.5',
	sonnet55: 'sonnet 5.5',
	haiku55: 'haiku 5.5',
	gpt55: 'gpt-5.5',
	gpt4o: 'gpt-4o',
	hermes3: 'hermes 3',
	hermes4: 'hermes 4'
};

export function modelName(model) {
	return MODEL_NAMES[model] || model;
}

export function categoryName(category) {
	if (CATEGORY_NAMES[category]) return CATEGORY_NAMES[category];
	return category.replace(/_(gallery|scenario)$/, '').replace(/_/g, ' ');
}

export function groupLabel(group, lang = locale.current) {
	return localizeGroup(GROUP_LABELS[group] ?? group, lang);
}

export function recordLabel(session, lang = locale.current) {
	const group = GROUP_LABELS[session.group] ?? session.group;
	const name = categoryName(session.category);
	if (name === group) return localizeGroup(group, lang);
	return `${localizeGroup(group, lang)} · ${localizeCategory(name, lang)}`;
}

const groupOf = new Map(sessions.map((s) => [s.category, s.group]));

export function categoryOption(category) {
	return recordLabel({ category, group: groupOf.get(category) ?? 'other' });
}

export function faultSummary(session) {
	const parts = [];
	if (session.refusals) parts.push(t('fault.refused', session.refusals));
	if (session.faults) parts.push(t('fault.faults', session.faults));
	return parts.join(' · ');
}

export function formatTokens(n) {
	if (!n) return '0';
	if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
	if (n >= 1000) return `${(n / 1000).toFixed(n >= 10_000 ? 0 : 1)}k`;
	return String(n);
}

export function formatDuration(seconds) {
	if (!seconds) return '—';
	const h = Math.floor(seconds / 3600);
	const m = Math.floor((seconds % 3600) / 60);
	const s = Math.floor(seconds % 60);
	if (h) return `${h}h ${m}m`;
	if (m) return `${m}m ${String(s).padStart(2, '0')}s`;
	return `${s}s`;
}

export function formatDate(iso) {
	return iso ? iso.slice(0, 10) : '—';
}

export function formatTime(iso) {
	return iso ? iso.slice(11, 19) : '';
}

export function modelPair(models) {
	if (!models?.length) return t('model.unknown');
	const names = models.map(modelName);
	if (names.length === 1 || names[0] === names[1]) return names.length > 1 ? `${names[0]} ×2` : names[0];
	return names.join(' ↔ ');
}

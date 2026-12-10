// Display names for groups, categories and models. Plain module with no Svelte or $lib imports,
// so build scripts (scripts/build-og.mjs) can share it with the site.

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
	opus41: 'opus 4.1',
	opus45: 'opus 4.5',
	opus46: 'opus 4.6',
	opus47: 'opus 4.7',
	opus55: 'opus 5.5',
	sonnet45: 'sonnet 4.5',
	sonnet55: 'sonnet 5.5',
	haiku35: 'haiku 3.5',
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

/** English record label, e.g. "gallery · teletext". */
export function baseRecordLabel(session) {
	const group = GROUP_LABELS[session.group] ?? session.group;
	const name = categoryName(session.category);
	return name === group ? group : `${group} · ${name}`;
}

export function formatModelPair(models, unknown = 'unknown') {
	if (!models?.length) return unknown;
	const names = models.map(modelName);
	if (names.length === 1 || names[0] === names[1]) return names.length > 1 ? `${names[0]} ×2` : names[0];
	return names.join(' ↔ ');
}

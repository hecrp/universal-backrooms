<script>
	import { tick } from 'svelte';
	import { ui } from '$lib/ui.svelte.js';
	import { t } from '$lib/i18n.svelte.js';
	import { loadIndex, searchText, textTerms } from '$lib/search.js';
	import {
		sessions,
		stats,
		facets,
		groupLabel,
		formatTokens,
		formatDate,
		modelPair,
		modelName,
		categoryOption,
		recordLabel,
		faultSummary
	} from '$lib/sessions.js';

	let { activeId = null } = $props();

	let listEl = $state();

	const SORTS = {
		date: (a, b) => String(b.start).localeCompare(String(a.start)),
		turns: (a, b) => b.turns - a.turns,
		tokens: (a, b) => b.tokens - a.tokens
	};

	// Catalogue number: stable, oldest record is 1.
	const pad = String(sessions.length).length;
	const numbers = new Map(sessions.map((s, i) => [s.id, String(sessions.length - i).padStart(pad, '0')]));

	const haystacks = new Map(
		sessions.map((s) => [
			s.id,
			// Both languages, so a search matches whichever names the reader sees.
			`${s.id} ${s.category} ${s.group} ${recordLabel(s, 'en')} ${recordLabel(s, 'es')} ${s.models.join(' ')} ${s.start ?? ''}`.toLowerCase()
		])
	);

	const categoryOptions = $derived(
		facets.categories.filter((c) => !ui.group || sessions.some((s) => s.category === c.value && s.group === ui.group))
	);

	// Full-text search: the transcript index is fetched the first time a query has a 3+ letter word.
	let textIndex = $state(null);
	let textStatus = $state('idle'); // idle | loading | ready | error
	const queryTerms = $derived(textTerms(ui.query));
	const textHits = $derived(textIndex && queryTerms.length ? searchText(textIndex, queryTerms) : new Map());

	$effect(() => {
		if (!queryTerms.length || textStatus !== 'idle') return;
		textStatus = 'loading';
		loadIndex()
			.then((index) => {
				textIndex = index;
				textStatus = 'ready';
			})
			.catch(() => (textStatus = 'error'));
	});

	/** Where a row links to: the first matching turn when the match came from the transcript. */
	function href(s) {
		const turn = textHits.get(s.id);
		return turn ? `/s/${s.id}#t-${turn + 1}` : `/s/${s.id}`;
	}

	const filtered = $derived.by(() => {
		const terms = ui.query.toLowerCase().split(/\s+/).filter(Boolean);
		return sessions
			.filter((s) => {
				if (ui.group && s.group !== ui.group) return false;
				if (ui.category && s.category !== ui.category) return false;
				if (ui.model && !s.models.includes(ui.model)) return false;
				if (ui.featured && !s.featured) return false;
				if (terms.length) {
					const hay = haystacks.get(s.id);
					return terms.every((t) => hay.includes(t)) || textHits.has(s.id);
				}
				return true;
			})
			.sort(SORTS[ui.sort]);
	});

	const hasFilters = $derived(!!(ui.query || ui.group || ui.category || ui.model || ui.featured));

	function setGroup(group) {
		ui.group = ui.group === group ? null : group;
		if (ui.category && !categoryOptions.some((c) => c.value === ui.category)) ui.category = null;
	}

	function clearFilters() {
		ui.query = '';
		ui.group = null;
		ui.category = null;
		ui.model = null;
		ui.featured = false;
	}

	$effect(() => {
		if (!activeId || !listEl) return;
		tick().then(() => {
			listEl?.querySelector(`[data-id="${CSS.escape(activeId)}"]`)?.scrollIntoView({ block: 'nearest' });
		});
	});
</script>

<div class="index">
	<div class="controls">
		<label class="search">
			<span class="prompt ui" aria-hidden="true">{t('index.find')}</span>
			<input
				id="session-search"
				type="search"
				placeholder={t('index.placeholder')}
				autocomplete="off"
				spellcheck="false"
				bind:value={ui.query}
			/>
			<kbd>/</kbd>
		</label>

		<div class="tabs ui" role="group" aria-label={t('index.groups')}>
			<button class="tab" aria-pressed={!ui.group} onclick={() => setGroup(null)}>
				{t('index.all')}<sup>{sessions.length}</sup>
			</button>
			{#each facets.groups as g (g.value)}
				<button class="tab" aria-pressed={ui.group === g.value} onclick={() => setGroup(g.value)}>
					{groupLabel(g.value)}<sup>{g.n}</sup>
				</button>
			{/each}
			{#if stats.featured}
				<button class="tab star" aria-pressed={ui.featured} onclick={() => (ui.featured = !ui.featured)}>
					★ {t('index.featured')}<sup>{stats.featured}</sup>
				</button>
			{/if}
		</div>

		<div class="selects ui">
			<select bind:value={ui.category} aria-label={t('index.category')}>
				<option value={null}>{t('index.anyCategory')}</option>
				{#each categoryOptions as c (c.value)}
					<option value={c.value}>{categoryOption(c.value)} ({c.n})</option>
				{/each}
			</select>
			<select bind:value={ui.model} aria-label={t('index.model')}>
				<option value={null}>{t('index.anyModel')}</option>
				{#each facets.models as m (m.value)}
					<option value={m.value}>{modelName(m.value)} ({m.n})</option>
				{/each}
			</select>
		</div>

		<div class="meta-row ui">
			<span class="count">{t('index.records', filtered.length)}</span>
			{#if queryTerms.length && textStatus === 'loading'}
				<span class="faint">{t('index.searchingText')}</span>
			{:else if queryTerms.length && textStatus === 'error'}
				<span class="err">{t('index.textUnavailable')}</span>
			{/if}
			{#if hasFilters}
				<button class="link" onclick={clearFilters}>{t('index.clear')}</button>
			{/if}
			<div class="sort" role="group" aria-label={t('index.sort')}>
				<span class="faint">{t('index.by')}</span>
				{#each Object.keys(SORTS) as key (key)}
					<button class="sort-btn" aria-pressed={ui.sort === key} onclick={() => (ui.sort = key)}>{t(`sort.${key}`)}</button>
				{/each}
			</div>
		</div>
	</div>

	<ol class="list" bind:this={listEl}>
		{#each filtered as s (s.id)}
			<li>
				<a
					href={href(s)}
					data-id={s.id}
					class="row"
					class:active={s.id === activeId}
					aria-current={s.id === activeId ? 'page' : undefined}
				>
					<span class="no ui">{numbers.get(s.id)}</span>
					<span class="cat">{#if s.featured}<span class="star" title={t('index.featuredOne')}>★</span> {/if}{recordLabel(s)}</span>
					<span class="date ui">{formatDate(s.start)}</span>
					<span class="models ui"
						>{#if textHits.has(s.id)}<span class="in-text" title={t('index.inTextTitle')}
								>{t('index.inText', textHits.get(s.id) + 1)}</span
							>{/if}{modelPair(s.models)}</span
					>
					<span class="nums ui">
						{#if faultSummary(s)}<span class="err">{faultSummary(s)}</span>{/if}
						{s.turns}t · {formatTokens(s.tokens)}
					</span>
				</a>
			</li>
		{:else}
			<li class="empty ui">
				{t('index.empty')}
				<button class="link" onclick={clearFilters}>{t('index.clearFilters')}</button>
			</li>
		{/each}
	</ol>
</div>

<style>
	.index {
		flex: 1;
		min-height: 0;
		display: flex;
		flex-direction: column;
	}

	.controls {
		flex: none;
		display: flex;
		flex-direction: column;
		gap: 12px;
		padding: 16px 16px 12px;
		border-bottom: 1px solid var(--line);
	}

	.search {
		display: flex;
		align-items: center;
		gap: 10px;
		height: 36px;
		padding: 0 2px;
		border-bottom: 1px solid var(--line-strong);
		color: var(--faint);
		transition: border-color 0.12s;
	}
	.search:focus-within {
		border-color: var(--lamp-fg);
	}
	.prompt {
		color: var(--faint);
	}
	.search:focus-within .prompt {
		color: var(--lamp-fg);
	}
	.search input {
		flex: 1;
		min-width: 0;
		background: none;
		border: 0;
		outline: none;
		color: var(--ink);
		font-family: var(--f-serif);
		font-size: 16px;
		font-style: italic;
	}
	.search input::placeholder {
		color: var(--faint);
	}
	.search input::-webkit-search-cancel-button {
		display: none;
	}

	.tabs {
		display: flex;
		flex-wrap: wrap;
		gap: 2px 2px;
		margin: 0 -6px;
	}
	.tab {
		display: inline-flex;
		align-items: baseline;
		height: 24px;
		padding: 0 6px;
		border: 0;
		background: none;
		color: var(--dim);
		font: inherit;
		line-height: 24px;
		cursor: pointer;
		transition: color 0.12s, background-color 0.12s;
	}
	.tab sup {
		top: 0;
		margin-left: 4px;
		font-size: 11px;
		line-height: 1;
		vertical-align: baseline;
		color: var(--faint);
	}
	.tab:hover {
		color: var(--ink);
	}
	.tab[aria-pressed='true'] {
		color: var(--on-lamp);
		background: var(--lamp);
	}
	.tab[aria-pressed='true'] sup {
		color: var(--on-lamp);
		opacity: 0.6;
	}

	.selects {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 6px;
	}
	select {
		height: 28px;
		min-width: 0;
		padding: 0 22px 0 8px;
		border: 1px solid var(--line);
		background: transparent;
		appearance: none;
		color: var(--dim);
		font: inherit;
		cursor: pointer;
		background-image: linear-gradient(45deg, transparent 50%, var(--faint) 50%),
			linear-gradient(135deg, var(--faint) 50%, transparent 50%);
		background-position:
			right 12px center,
			right 8px center;
		background-size: 4px 4px;
		background-repeat: no-repeat;
	}
	select:hover {
		border-color: var(--line-strong);
		color: var(--ink);
	}
	select option {
		background: var(--bg);
		color: var(--ink);
	}

	.meta-row {
		display: flex;
		align-items: center;
		gap: 10px;
		color: var(--faint);
	}
	.count {
		color: var(--dim);
	}
	.faint {
		color: var(--faint);
	}

	.sort {
		margin-left: auto;
		display: flex;
		align-items: center;
		gap: 2px;
	}
	.sort-btn {
		padding: 2px 5px;
		background: none;
		border: 0;
		color: var(--faint);
		font: inherit;
		cursor: pointer;
	}
	.sort-btn:hover {
		color: var(--ink);
	}
	.sort-btn[aria-pressed='true'] {
		color: var(--ink);
		box-shadow: inset 0 -2px 0 var(--lamp);
	}

	.link {
		padding: 0;
		background: none;
		border: 0;
		color: var(--dim);
		font: inherit;
		text-decoration: underline;
		text-underline-offset: 3px;
		cursor: pointer;
	}
	.link:hover {
		color: var(--ink);
	}

	.list {
		flex: 1;
		min-height: 0;
		overflow-y: auto;
		margin: 0;
		padding: 0 0 24px;
		list-style: none;
	}

	.row {
		position: relative;
		display: grid;
		grid-template-columns: 40px minmax(0, 1fr) auto;
		grid-template-areas:
			'no cat date'
			'no models nums';
		align-items: baseline;
		column-gap: 10px;
		row-gap: 2px;
		padding: 10px 16px 11px 10px;
		color: inherit;
		text-decoration: none;
		border-bottom: 1px solid var(--line);
		transition: background-color 0.1s;
	}
	.row:hover {
		background: var(--surface);
	}
	.row.active {
		background: var(--surface);
		box-shadow: inset 3px 0 0 var(--lamp);
	}

	.no {
		grid-area: no;
		justify-self: end;
		color: var(--faint);
		padding: 0 3px;
	}
	.row.active .no {
		background: var(--lamp);
		color: var(--on-lamp);
	}

	.cat {
		grid-area: cat;
		font-size: 16px;
		line-height: 1.25;
		font-variation-settings: 'opsz' 16;
		color: var(--ink);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.date {
		grid-area: date;
		justify-self: end;
		color: var(--faint);
		white-space: nowrap;
	}
	.models {
		grid-area: models;
		color: var(--dim);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.nums {
		grid-area: nums;
		justify-self: end;
		color: var(--faint);
		white-space: nowrap;
	}
	.err {
		color: var(--danger);
		margin-right: 4px;
	}
	.star {
		color: var(--lamp-fg);
	}
	.in-text {
		margin-right: 8px;
		padding: 0 4px;
		color: var(--lamp-fg);
		border: 1px solid var(--lamp-line);
	}

	.empty {
		padding: 32px 16px;
		color: var(--faint);
		display: flex;
		gap: 8px;
	}
</style>

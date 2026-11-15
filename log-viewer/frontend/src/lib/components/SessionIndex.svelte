<script>
	import { tick } from 'svelte';
	import { ui } from '$lib/ui.svelte.js';
	import {
		sessions,
		facets,
		GROUP_LABELS,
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

	const haystacks = new Map(
		sessions.map((s) => [s.id, `${s.id} ${s.category} ${s.group} ${s.models.join(' ')} ${s.start ?? ''}`.toLowerCase()])
	);

	const categoryOptions = $derived(
		facets.categories.filter((c) => !ui.group || sessions.some((s) => s.category === c.value && s.group === ui.group))
	);

	const filtered = $derived.by(() => {
		const terms = ui.query.toLowerCase().split(/\s+/).filter(Boolean);
		return sessions
			.filter((s) => {
				if (ui.group && s.group !== ui.group) return false;
				if (ui.category && s.category !== ui.category) return false;
				if (ui.model && !s.models.includes(ui.model)) return false;
				if (terms.length) {
					const hay = haystacks.get(s.id);
					return terms.every((t) => hay.includes(t));
				}
				return true;
			})
			.sort(SORTS[ui.sort]);
	});

	const hasFilters = $derived(!!(ui.query || ui.group || ui.category || ui.model));

	function setGroup(group) {
		ui.group = ui.group === group ? null : group;
		if (ui.category && !categoryOptions.some((c) => c.value === ui.category)) ui.category = null;
	}

	function clearFilters() {
		ui.query = '';
		ui.group = null;
		ui.category = null;
		ui.model = null;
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
			<svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true">
				<circle cx="7" cy="7" r="4.5" />
				<path d="m10.5 10.5 3.5 3.5" />
			</svg>
			<input
				id="session-search"
				type="search"
				placeholder="Search sessions"
				autocomplete="off"
				spellcheck="false"
				bind:value={ui.query}
			/>
			<kbd>/</kbd>
		</label>

		<div class="groups" role="group" aria-label="Category group">
			<button class="chip" aria-pressed={!ui.group} onclick={() => setGroup(null)}>
				all <span>{sessions.length}</span>
			</button>
			{#each facets.groups as g (g.value)}
				<button class="chip" aria-pressed={ui.group === g.value} onclick={() => setGroup(g.value)}>
					{GROUP_LABELS[g.value] ?? g.value} <span>{g.n}</span>
				</button>
			{/each}
		</div>

		<div class="selects">
			<select bind:value={ui.category} aria-label="Category">
				<option value={null}>any category</option>
				{#each categoryOptions as c (c.value)}
					<option value={c.value}>{categoryOption(c.value)} ({c.n})</option>
				{/each}
			</select>
			<select bind:value={ui.model} aria-label="Model">
				<option value={null}>any model</option>
				{#each facets.models as m (m.value)}
					<option value={m.value}>{modelName(m.value)} ({m.n})</option>
				{/each}
			</select>
		</div>

		<div class="meta-row">
			<span class="label">{filtered.length} {filtered.length === 1 ? 'session' : 'sessions'}</span>
			{#if hasFilters}
				<button class="link" onclick={clearFilters}>clear</button>
			{/if}
			<div class="sort" role="group" aria-label="Sort">
				{#each Object.keys(SORTS) as key (key)}
					<button class="sort-btn" aria-pressed={ui.sort === key} onclick={() => (ui.sort = key)}>{key}</button>
				{/each}
			</div>
		</div>
	</div>

	<ol class="list" bind:this={listEl}>
		{#each filtered as s (s.id)}
			<li>
				<a
					href="/s/{s.id}"
					data-id={s.id}
					class="row"
					class:active={s.id === activeId}
					aria-current={s.id === activeId ? 'page' : undefined}
				>
					<span class="row-top">
						<span class="cat">{recordLabel(s)}</span>
						<span class="date">{formatDate(s.start)}</span>
					</span>
					<span class="row-bottom">
						<span class="models">{modelPair(s.models)}</span>
						<span class="nums">
							{s.turns}t · {formatTokens(s.tokens)}
							{#if faultSummary(s)}<span class="err">{faultSummary(s)}</span>{/if}
						</span>
					</span>
				</a>
			</li>
		{:else}
			<li class="empty mono">
				no sessions match.
				<button class="link" onclick={clearFilters}>clear filters</button>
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
		gap: 10px;
		padding: 14px 14px 10px;
		border-bottom: 1px solid var(--line);
	}

	.search {
		display: flex;
		align-items: center;
		gap: 8px;
		height: 34px;
		padding: 0 10px;
		border: 1px solid var(--line-strong);
		background: var(--bg-raised);
		color: var(--faint);
		transition: border-color 0.15s;
	}
	.search:focus-within {
		border-color: var(--faint);
		color: var(--dim);
	}
	.search input {
		flex: 1;
		min-width: 0;
		background: none;
		border: 0;
		outline: none;
		color: var(--ink);
		font: inherit;
		font-size: 13px;
	}
	.search input::placeholder {
		color: var(--faint);
	}
	.search input::-webkit-search-cancel-button {
		display: none;
	}

	.groups {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
	}

	.chip {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		height: 24px;
		padding: 0 8px;
		border: 1px solid var(--line);
		background: none;
		color: var(--dim);
		font-family: 'JetBrains Mono', monospace;
		font-size: 11px;
		cursor: pointer;
		transition:
			color 0.15s,
			border-color 0.15s;
	}
	.chip span {
		color: var(--faint);
	}
	.chip:hover {
		color: var(--ink);
		border-color: var(--line-strong);
	}
	.chip[aria-pressed='true'] {
		color: var(--lamp);
		border-color: rgba(201, 195, 154, 0.35);
		background: var(--lamp-soft);
	}

	.selects {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 6px;
	}
	select {
		height: 28px;
		min-width: 0;
		padding: 0 24px 0 8px;
		border: 1px solid var(--line);
		background: var(--bg)
			url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='8' height='5' fill='none' stroke='%2355544e'%3E%3Cpath d='m.5.5 3.5 3.5 3.5-3.5'/%3E%3C/svg%3E")
			no-repeat right 8px center;
		appearance: none;
		color: var(--dim);
		font-family: 'JetBrains Mono', monospace;
		font-size: 11px;
		cursor: pointer;
	}
	select:hover {
		border-color: var(--line-strong);
	}

	.meta-row {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.sort {
		margin-left: auto;
		display: flex;
	}
	.sort-btn {
		padding: 2px 6px;
		background: none;
		border: 0;
		color: var(--faint);
		font-family: 'JetBrains Mono', monospace;
		font-size: 10.5px;
		letter-spacing: 0.04em;
		cursor: pointer;
	}
	.sort-btn:hover {
		color: var(--dim);
	}
	.sort-btn[aria-pressed='true'] {
		color: var(--ink);
		text-decoration: underline;
		text-underline-offset: 4px;
		text-decoration-color: var(--lamp);
	}

	.link {
		padding: 0;
		background: none;
		border: 0;
		color: var(--dim);
		font-family: 'JetBrains Mono', monospace;
		font-size: 10.5px;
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
		padding: 4px 0 24px;
		list-style: none;
	}

	.row {
		position: relative;
		display: flex;
		flex-direction: column;
		gap: 3px;
		padding: 9px 14px 9px 16px;
		color: inherit;
		text-decoration: none;
		border-bottom: 1px solid rgba(31, 31, 29, 0.6);
		transition: background-color 0.12s;
	}
	.row:hover {
		background: var(--surface);
	}
	.row.active {
		background: var(--surface);
	}
	.row.active::before {
		content: '';
		position: absolute;
		left: 0;
		top: 0;
		bottom: 0;
		width: 2px;
		background: var(--lamp);
	}

	.row-top,
	.row-bottom {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: 12px;
		min-width: 0;
	}

	.cat {
		font-size: 13px;
		color: var(--ink);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.row.active .cat {
		color: var(--lamp);
	}

	.date,
	.models,
	.nums {
		font-family: 'JetBrains Mono', monospace;
		font-size: 10.5px;
		white-space: nowrap;
	}
	.date,
	.nums {
		color: var(--faint);
		flex: none;
	}
	.models {
		color: var(--dim);
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.err {
		color: var(--danger);
	}

	.empty {
		padding: 32px 16px;
		color: var(--faint);
		font-size: 12px;
		display: flex;
		gap: 8px;
	}
</style>

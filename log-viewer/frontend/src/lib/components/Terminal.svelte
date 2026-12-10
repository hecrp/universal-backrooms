<script>
	import { onMount, onDestroy, tick } from 'svelte';
	import { browser } from '$app/environment';
	import { goto, replaceState } from '$app/navigation';
	import { page } from '$app/state';
	import { renderTurn, stripAnsi } from '$lib/ansi.js';
	import { ui, prefs, setFontSize, isTypingTarget } from '$lib/ui.svelte.js';
	// `t` is the turn in this component's loops, so the translator is `tr`.
	import { t as tr } from '$lib/i18n.svelte.js';
	import {
		neighbours,
		formatTokens,
		formatDuration,
		formatDate,
		formatTime,
		modelPair,
		recordLabel,
		faultSummary
	} from '$lib/sessions.js';

	let { session } = $props();

	let frameEl = $state();
	let scrollEl = $state();
	let active = $state(0);
	let fullscreen = $state(false);
	let notice = $state('');
	let mounted = false;

	const near = $derived(neighbours(session.id));
	const actors = $derived([...new Set(session.turns.map((t) => t.actor))]);
	const rendered = $derived(session.turns.map((t) => renderTurn(t.content)));

	// Events are slotted before the first turn that happened after them.
	const eventsBefore = $derived.by(() => {
		const slots = session.turns.map(() => []);
		const tail = [];
		for (const ev of session.events) {
			const i = ev.ts ? session.turns.findIndex((t) => t.ts && t.ts > ev.ts) : -1;
			(i === -1 ? tail : slots[i]).push(ev);
		}
		return { slots, tail };
	});

	const reducedMotion = browser && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

	// ---------- navigation ----------
	function turnEl(i) {
		return scrollEl?.querySelector(`#t-${i + 1}`);
	}

	function goToTurn(i, smooth = true) {
		const clamped = Math.max(0, Math.min(session.turns.length - 1, i));
		const el = turnEl(clamped);
		if (!el || !scrollEl) return;
		active = clamped;
		scrollEl.scrollTo({ top: el.offsetTop - 12, behavior: smooth && !reducedMotion ? 'smooth' : 'auto' });
		syncHash(clamped);
	}

	let hashTimer;

	// Narrow portrait screens cut wide ASCII art: suggest rotating, smaller text or wrapping.
	const NOTICE_KEY = 'backrooms:rotate-notice';
	let portrait = $state(false);
	let noticeDismissed = $state(false);
	$effect(() => {
		noticeDismissed = localStorage.getItem(NOTICE_KEY) === '1';
		const mq = window.matchMedia('(max-width: 700px) and (orientation: portrait)');
		portrait = mq.matches;
		const on = () => (portrait = mq.matches);
		mq.addEventListener('change', on);
		return () => mq.removeEventListener('change', on);
	});
	function dismissNotice() {
		noticeDismissed = true;
		try {
			localStorage.setItem(NOTICE_KEY, '1');
		} catch {}
	}
	function syncHash(i) {
		if (!mounted) return;
		clearTimeout(hashTimer);
		hashTimer = setTimeout(() => {
			const hash = i > 0 ? `#t-${i + 1}` : '';
			if (location.hash !== hash) replaceState(`${page.url.pathname}${hash}`, page.state);
		}, 250);
	}

	let scrollTicking = false;
	function onScroll() {
		if (scrollTicking) return;
		scrollTicking = true;
		requestAnimationFrame(() => {
			scrollTicking = false;
			if (!scrollEl) return;
			const y = scrollEl.scrollTop + scrollEl.clientHeight * 0.25;
			let current = 0;
			for (let i = 0; i < session.turns.length; i++) {
				const el = turnEl(i);
				if (el && el.offsetTop <= y) current = i;
				else break;
			}
			const atBottom = scrollEl.scrollTop + scrollEl.clientHeight >= scrollEl.scrollHeight - 4;
			if (atBottom) current = session.turns.length - 1;
			if (current !== active) {
				active = current;
				syncHash(current);
			}
		});
	}

	// ---------- actions ----------
	function flash(message) {
		notice = message;
		setTimeout(() => notice === message && (notice = ''), 1600);
	}

	async function copy(text, message) {
		try {
			await navigator.clipboard.writeText(text);
			flash(message);
		} catch {
			flash(tr('term.copyFailed'));
		}
	}

	function copyTurnLink(i = active) {
		copy(`${location.origin}/s/${session.id}#t-${i + 1}`, tr('term.linkCopied', i + 1));
	}

	function copyTurn(i) {
		copy(stripAnsi(session.turns[i].content), tr('term.turnCopied', i + 1));
	}

	function asPlainText() {
		const lines = [
			`# ${session.id}`,
			`# ${session.category} · ${modelPair(session.models)} · ${session.start ?? ''}`,
			''
		];
		session.turns.forEach((t, i) => {
			lines.push(`── turn ${i + 1} · ${t.actor}${t.model ? ` (${t.model})` : ''} · ${t.ts ?? ''} ──`, '');
			lines.push(stripAnsi(t.content), '');
		});
		return lines.join('\n');
	}

	function downloadTxt() {
		const blob = new Blob([asPlainText()], { type: 'text/plain;charset=utf-8' });
		const url = URL.createObjectURL(blob);
		const a = Object.assign(document.createElement('a'), { href: url, download: `${session.id}.txt` });
		a.click();
		URL.revokeObjectURL(url);
	}

	function toggleFocus() {
		ui.focus = !ui.focus;
	}

	async function toggleFullscreen() {
		if (document.fullscreenElement) await document.exitFullscreen();
		else await frameEl?.requestFullscreen?.().catch(() => flash(tr('term.fsUnavailable')));
	}

	function onFullscreenChange() {
		fullscreen = document.fullscreenElement === frameEl;
	}

	function onKeydown(e) {
		if (isTypingTarget(e.target) || e.metaKey || e.ctrlKey || e.altKey || ui.shortcuts) return;
		const k = e.key;
		const handled = {
			j: () => goToTurn(active + 1),
			k: () => goToTurn(active - 1),
			g: () => goToTurn(0),
			G: () => goToTurn(session.turns.length - 1),
			f: toggleFocus,
			F: toggleFullscreen,
			w: () => (prefs.wrap = !prefs.wrap),
			'+': () => setFontSize(prefs.fontSize + 1),
			'=': () => setFontSize(prefs.fontSize + 1),
			'-': () => setFontSize(prefs.fontSize - 1),
			0: () => setFontSize(13),
			c: () => copyTurnLink(),
			'[': () => near.prev && goto(`/s/${near.prev.id}`),
			']': () => near.next && goto(`/s/${near.next.id}`),
			Escape: () => {
				if (ui.focus) ui.focus = false;
			}
		}[k];
		if (!handled) return;
		e.preventDefault();
		handled();
	}

	// Reset per-session state when navigating between sessions.
	let lastId = null;
	$effect(() => {
		const id = session.id;
		if (id === lastId) return;
		lastId = id;
		active = 0;
		tick().then(() => {
			const m = location.hash.match(/^#t-(\d+)$/);
			if (m) {
				const i = Number(m[1]) - 1;
				active = Math.max(0, Math.min(session.turns.length - 1, i));
				const el = turnEl(active);
				if (el && scrollEl) scrollEl.scrollTop = el.offsetTop - 12;
			} else {
				scrollEl?.scrollTo({ top: 0 });
			}
		});
	});

	onMount(() => {
		mounted = true;
		document.addEventListener('fullscreenchange', onFullscreenChange);
	});

	onDestroy(() => {
		if (!browser) return;
		clearTimeout(hashTimer);
		document.removeEventListener('fullscreenchange', onFullscreenChange);
	});

	function actorClass(actor) {
		return actors.indexOf(actor) % 2 === 0 ? 'a' : 'b';
	}

	function turnMeta(t) {
		const parts = [formatTime(t.ts)];
		if (t.tokens?.total) parts.push(`${formatTokens(t.tokens.total)} tok`);
		if (t.latency) parts.push(`${(t.latency / 1000).toFixed(1)}s`);
		return parts.filter(Boolean).join(' · ');
	}
</script>

{#snippet incident(ev)}
	<div class="event ui {ev.kind}">
		<span class="tag">{tr(`event.${ev.kind}`)}</span>
		{#if ev.ts}<span class="when">{formatTime(ev.ts)}</span>{/if}
		{#if ev.actor}<span class="who">{ev.actor.toLowerCase()}</span>{/if}
		{#if ev.attempt}<span class="when">{tr('term.attempt', ev.attempt)}</span>{/if}
		<span class="reason">{ev.reason}</span>
	</div>
{/snippet}

<svelte:window onkeydown={onKeydown} />

<section
	class="frame"
	class:fx={prefs.fx}
	class:fullscreen
	bind:this={frameEl}
	style="--term-font-size: {prefs.fontSize}px"
	aria-label={tr('term.aria')}
>
	<header class="bar">
		<div class="title">
			<span class="cat">{recordLabel(session)}</span>
			<span class="models ui">{modelPair(session.models)}</span>
			{#if session.featured}<span class="star ui" title={tr('term.featured')}>{tr('term.featuredTag')}</span>{/if}
			<span class="facts ui">
				<span>{formatDate(session.start)}</span>
				<span>{tr('term.turns', session.turns.length)}</span>
				<span>{tr('term.tokens', formatTokens(session.tokens))}</span>
				<span>{formatDuration(session.duration)}</span>
			</span>
		</div>

		<div class="tools">
			{#if notice}
				<span class="notice ui" role="status">{notice}</span>
			{/if}
			<div class="tool-group">
				<button class="btn" aria-pressed={prefs.wrap} onclick={() => (prefs.wrap = !prefs.wrap)} title={tr('term.wrapTitle')}>
					{tr('term.wrap')}
				</button>
				<div class="font">
					<button class="icon-btn" onclick={() => setFontSize(prefs.fontSize - 1)} aria-label={tr('term.smaller')} title={tr('term.smaller')}>A−</button>
					<span class="ui size">{prefs.fontSize}</span>
					<button class="icon-btn" onclick={() => setFontSize(prefs.fontSize + 1)} aria-label={tr('term.larger')} title={tr('term.larger')}>A+</button>
				</div>
			</div>
			<div class="tool-group">
				<details class="menu">
					<summary class="icon-btn" aria-label={tr('term.download')} title={tr('term.download')}>
						<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M8 2v8m-3.5-3.5L8 10l3.5-3.5M3 13h10" /></svg>
					</summary>
					<div class="menu-pop">
						<button onclick={downloadTxt}>{tr('term.txt')}</button>
						<a href="/data/s/{session.id}.json" download="{session.id}.json">{tr('term.json')}</a>
					</div>
				</details>
				<button class="icon-btn" onclick={() => copyTurnLink()} aria-label={tr('term.copyLink')} title={tr('term.copyLink')}>
					<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M6.5 9.5l3-3M7 4.5l1-1a2.5 2.5 0 013.5 3.5l-1 1M9 11.5l-1 1A2.5 2.5 0 014.5 9l1-1" /></svg>
				</button>
			</div>
			<div class="tool-group">
				<button class="icon-btn" aria-pressed={ui.focus} onclick={toggleFocus} aria-label={tr('term.focus')} title={tr('term.focus')}>
					{#if ui.focus}
						<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M6 2v4H2M10 2v4h4M6 14v-4H2M10 14v-4h4" /></svg>
					{:else}
						<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M2 6V2h4M14 6V2h-4M2 10v4h4M14 10v4h-4" /></svg>
					{/if}
				</button>
				<button class="icon-btn" aria-pressed={fullscreen} onclick={toggleFullscreen} aria-label={tr('term.fullscreen')} title={tr('term.fullscreen')}>
					<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="2.5" y="3.5" width="11" height="9" /><path d="M5 6h2M5 6v2M11 10H9M11 10V8" /></svg>
				</button>
			</div>
		</div>
	</header>

	{#if portrait && !noticeDismissed}
		<div class="rotate-notice ui" role="note">
			<span class="rn-icon" aria-hidden="true">⟲</span>
			<span class="rn-text">{tr('term.rotateNotice')}</span>
			<span class="rn-actions">
				<button class="btn" onclick={() => setFontSize(Math.min(prefs.fontSize, 10))}>{tr('term.rotateSmaller')}</button>
				<button class="btn" aria-pressed={prefs.wrap} onclick={() => (prefs.wrap = true)}>{tr('term.wrap')}</button>
				<button class="btn" onclick={dismissNotice}>{tr('term.rotateOk')}</button>
			</span>
		</div>
	{/if}

	<div class="viewport screen">
		<div
			class="scroll"
			bind:this={scrollEl}
			onscroll={onScroll}
			role="region"
			aria-label={tr('term.transcript')}
			tabindex="-1"
		>
			<div class="log ansi" class:wrap={prefs.wrap}>
				<div class="boot">
					<div><span class="dim">{tr('term.session')}</span> {session.id}</div>
					<div class="dim">
						{session.start ?? tr('term.unknownStart')} · {tr('term.turns', session.turns.length)} · {session.language}
						{#if session.template}· {tr('term.template')} {session.template}{/if}
					</div>
				</div>

				{#each session.turns as t, i (i)}
					{#each eventsBefore.slots[i] as ev, j (j)}
						{@render incident(ev)}
					{/each}
					<article class="turn {actorClass(t.actor)}" id="t-{i + 1}" class:current={i === active}>
						<header class="turn-head ui">
							<a class="n" href="#t-{i + 1}" onclick={(e) => { e.preventDefault(); goToTurn(i); }}>{String(i + 1).padStart(2, '0')}</a>
							<span class="who">{t.actor.toLowerCase()}</span>
							{#if t.model}<span class="model">@{t.model}</span>{/if}
							<span class="rule" aria-hidden="true"></span>
							<span class="tmeta">{turnMeta(t)}</span>
							<button class="turn-act" onclick={() => copyTurn(i)} title={tr('term.copyTitle')}>{tr('term.copy')}</button>
							<button class="turn-act" onclick={() => copyTurnLink(i)} title={tr('term.linkTitle')}>{tr('term.link')}</button>
						</header>
						<pre class="content">{@html rendered[i]}</pre>
					</article>
				{/each}

				{#each eventsBefore.tail as ev, j (j)}
					{@render incident(ev)}
				{/each}

				<footer class="eof ui">
					<div class="eof-rule"><span>{tr('term.eof')}</span></div>
					<nav class="eof-nav">
						{#if near.prev}
							<a href="/s/{near.prev.id}"><span class="dim">{tr('term.newer')}</span> {recordLabel(near.prev)} · {modelPair(near.prev.models)}</a>
						{:else}<span></span>{/if}
						{#if near.next}
							<a href="/s/{near.next.id}">{recordLabel(near.next)} · {modelPair(near.next.models)} <span class="dim">{tr('term.older')}</span></a>
						{/if}
					</nav>
				</footer>
			</div>
		</div>

		{#if session.turns.length > 1}
			<nav class="rail" aria-label={tr('term.turnsNav')}>
				{#each session.turns as t, i (i)}
					<button
						class="tick {actorClass(t.actor)}"
						class:on={i === active}
						onclick={() => goToTurn(i)}
						aria-label={tr('term.turnAria', { n: i + 1, actor: t.actor })}
						title="{i + 1} · {t.actor}"
					></button>
				{/each}
			</nav>
		{/if}

	</div>

	<div class="status ui">
		<span>{tr('term.position', { i: active + 1, n: session.turns.length })}</span>
		<span class="hint">
			<span><kbd>j</kbd><kbd>k</kbd> {tr('term.hintTurns')}</span>
			<span><kbd>f</kbd> {tr('term.hintFocus')}</span>
			<span><kbd>?</kbd> {tr('term.hintKeys')}</span>
		</span>
		{#if faultSummary(session)}<span class="errs">{faultSummary(session)}</span>{/if}
	</div>
</section>

<style>
	.frame {
		position: relative;
		flex: 1;
		min-height: 0;
		display: flex;
		flex-direction: column;
	}
	.frame.fullscreen {
		height: 100vh;
	}

	.bar {
		flex: none;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		min-height: 56px;
		padding: 8px 12px 8px 22px;
		border-bottom: 1px solid var(--line);
		background: var(--glass);
		flex-wrap: wrap;
	}

	.title {
		display: flex;
		align-items: baseline;
		gap: 4px 14px;
		min-width: 0;
		flex-wrap: wrap;
	}
	.cat {
		color: var(--ink);
		font-family: var(--f-serif);
		font-size: 22px;
		font-style: italic;
		font-variation-settings: 'opsz' 24;
		letter-spacing: -0.01em;
		line-height: 1.1;
	}
	.models {
		color: var(--ink);
		padding: 0 4px;
		box-shadow: inset 0 -1px 0 var(--line-strong);
	}
	.star {
		color: var(--on-lamp);
		background: var(--lamp);
		padding: 0 4px;
	}
	.facts {
		display: inline-flex;
		gap: 14px;
		color: var(--faint);
	}
	.facts span + span::before {
		content: '·';
		margin-right: 14px;
		color: var(--line-strong);
	}

	.tools {
		display: flex;
		align-items: center;
		gap: 10px;
		margin-left: auto;
	}
	.tool-group {
		display: flex;
		align-items: center;
		gap: 4px;
		padding-left: 10px;
		border-left: 1px solid var(--line);
	}
	.font {
		display: flex;
		align-items: center;
	}
	.font .icon-btn {
		width: 26px;
	}
	.size {
		color: var(--faint);
		min-width: 18px;
		text-align: center;
	}
	.notice {
		padding: 2px 6px;
		background: var(--lamp);
		color: var(--on-lamp);
	}

	.menu {
		position: relative;
	}
	.menu summary {
		list-style: none;
	}
	.menu summary::-webkit-details-marker {
		display: none;
	}
	.menu-pop {
		position: absolute;
		right: 0;
		top: calc(100% + 6px);
		z-index: 20;
		display: flex;
		flex-direction: column;
		min-width: 180px;
		border: 1px solid var(--line-strong);
		background: var(--bg-raised);
		box-shadow: 4px 4px 0 var(--line);
	}
	.menu-pop > * {
		padding: 9px 12px;
		background: none;
		border: 0;
		color: var(--dim);
		font-family: var(--f-ui);
		font-size: 11px;
		text-align: left;
		text-decoration: none;
		cursor: pointer;
	}
	.menu-pop > *:hover {
		background: var(--surface);
		color: var(--ink);
	}

	.viewport {
		position: relative;
		flex: 1;
		min-height: 0;
		display: flex;
		background: var(--bg);
	}
	/* Day: the transcript stays a dark screen, set into the page. */
	:global([data-theme='day']) .viewport {
		/* .viewport carries the night palette, so the bezel names day colours directly. */
		margin: 0 14px;
		border: 1px solid #1e1b12;
		box-shadow:
			0 0 0 4px #ebe3c4,
			0 0 0 5px #bcae84;
	}
	:global([data-theme='day']) .frame.fullscreen .viewport {
		margin: 0;
		border: 0;
		box-shadow: none;
	}

	.fx .viewport::after {
		content: '';
		position: absolute;
		inset: 0;
		pointer-events: none;
		background:
			radial-gradient(ellipse at 50% 40%, transparent 55%, rgba(0, 0, 0, 0.35) 100%),
			url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 0.05 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
	}

	.scroll {
		position: relative;
		flex: 1;
		min-width: 0;
		overflow: auto;
		outline: none;
	}

	.log {
		position: relative;
		padding: 24px 40px 48px 28px;
		font-family: 'JetBrains Mono', ui-monospace, Menlo, monospace;
		font-size: var(--term-font-size);
		line-height: 1.55;
		color: var(--ink);
		min-width: min-content;
	}
	.log.wrap {
		min-width: 0;
	}
	.boot {
		margin-bottom: 28px;
		font-size: 0.92em;
		line-height: 1.7;
		color: var(--dim);
	}
	.dim {
		color: var(--faint);
	}

	.turn {
		--actor: var(--actor-a);
		margin-bottom: 30px;
		scroll-margin-top: 12px;
	}
	.turn.b {
		--actor: var(--actor-b);
	}

	.turn-head {
		position: sticky;
		left: 0;
		display: flex;
		align-items: center;
		gap: 8px;
		max-width: calc(100cqw - 68px);
		margin-bottom: 10px;
		color: var(--faint);
		white-space: nowrap;
	}
	.scroll {
		container-type: inline-size;
	}
	.n {
		color: var(--faint);
		text-decoration: none;
		padding: 1px 5px;
		border: 1px solid var(--line-strong);
	}
	.n:hover {
		color: var(--ink);
	}
	.turn.current .n {
		color: var(--bg);
		background: var(--actor);
		border-color: var(--actor);
	}
	.who {
		color: var(--actor);
	}
	.model {
		color: var(--dim);
	}
	.rule {
		flex: 1;
		min-width: 24px;
		height: 1px;
		background: var(--line);
	}
	.tmeta {
		color: var(--faint);
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.turn-act {
		padding: 0 2px;
		background: none;
		border: 0;
		color: var(--faint);
		font: inherit;
		cursor: pointer;
		opacity: 0;
		transition: opacity 0.15s;
	}
	.turn:hover .turn-act,
	.turn-act:focus-visible {
		opacity: 1;
	}
	.turn-act:hover {
		color: var(--ink);
	}

	.content {
		margin: 0;
		padding-left: 14px;
		border-left: 1px solid color-mix(in srgb, var(--actor) 22%, transparent);
		font: inherit;
		white-space: pre;
		tab-size: 4;
	}
	.wrap .content {
		white-space: pre-wrap;
		overflow-wrap: anywhere;
	}

	.content :global(.fence) {
		display: block;
		width: fit-content;
		min-width: min(100%, 48ch);
		margin: 0.5em 0 0.9em;
		padding: 0.55em 1.1em;
		background: rgba(255, 255, 250, 0.022);
		border-left: 1px solid var(--line-strong);
	}
	.wrap .content :global(.fence) {
		width: auto;
	}

	.event {
		position: sticky;
		left: 0;
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 4px 14px;
		max-width: calc(100cqw - 68px);
		margin: 0 0 18px;
		padding: 8px 12px;
		border-left: 2px solid var(--danger);
		background: rgba(176, 103, 92, 0.07);
		line-height: 1.45;
		color: var(--dim);
	}
	.event.conditions {
		border-left-color: var(--line-strong);
		background: transparent;
		color: var(--faint);
	}
	.event .tag {
		color: var(--danger);
	}
	.event.conditions .tag,
	.event .who,
	.event .when {
		color: var(--faint);
	}
	.event .reason {
		color: var(--ink);
	}
	.event.conditions .reason {
		color: var(--dim);
	}

	.eof {
		position: sticky;
		left: 0;
		max-width: calc(100cqw - 68px);
		margin-top: 48px;
	}
	.eof-rule {
		display: flex;
		align-items: center;
		gap: 12px;
		color: var(--faint);
	}
	.eof-rule::before,
	.eof-rule::after {
		content: '';
		flex: 1;
		height: 1px;
		background: var(--line);
	}
	.eof-nav {
		display: flex;
		justify-content: space-between;
		gap: 16px;
		margin-top: 18px;
	}
	.eof-nav a {
		color: var(--dim);
		text-decoration: none;
	}
	.eof-nav a:hover {
		color: var(--ink);
	}

	.rail {
		flex: none;
		width: 20px;
		display: flex;
		flex-direction: column;
		justify-content: center;
		gap: 2px;
		padding: 16px 0;
		border-left: 1px solid var(--line);
		position: relative;
		z-index: 1;
	}
	.tick {
		flex: 0 1 14px;
		min-height: 2px;
		width: 100%;
		padding: 0;
		border: 0;
		background: none;
		cursor: pointer;
		position: relative;
	}
	.tick::after {
		content: '';
		position: absolute;
		left: 6px;
		right: 6px;
		top: 50%;
		height: max(1px, 40%);
		transform: translateY(-50%);
		background: var(--line-strong);
		transition: background-color 0.15s, left 0.15s, right 0.15s;
	}
	.tick:hover::after {
		background: var(--dim);
		left: 4px;
		right: 4px;
	}
	.tick.on::after {
		background: var(--actor-a);
		left: 3px;
		right: 3px;
	}
	.tick.b.on::after {
		background: var(--actor-b);
	}
	.status {
		flex: none;
		display: flex;
		align-items: center;
		gap: 16px;
		height: 30px;
		padding: 0 22px;
		border-top: 1px solid var(--line);
		background: var(--glass);
		color: var(--faint);
	}
	.status .hint {
		display: flex;
		align-items: center;
		gap: 14px;
		margin-left: auto;
	}
	.hint > span {
		display: inline-flex;
		align-items: center;
		gap: 5px;
	}
	.status kbd {
		height: 16px;
		min-width: 16px;
	}
	.status kbd + kbd {
		margin-left: -4px;
	}
	.errs {
		color: var(--danger);
	}

	@media (max-width: 900px) {
		.bar {
			padding: 8px 10px 8px 14px;
		}
		.facts {
			display: none;
		}
		.tools {
			width: 100%;
			justify-content: space-between;
			gap: 6px;
		}
		.tool-group:first-of-type {
			border-left: 0;
			padding-left: 0;
		}
		.log {
			padding: 18px 16px 40px 14px;
		}
		:global([data-theme='day']) .viewport {
			margin: 0;
			box-shadow: none;
			border-width: 1px 0;
		}
		.rail,
		.status .hint {
			display: none;
		}
		.turn-head,
		.event,
		.eof {
			max-width: calc(100cqw - 30px);
		}
		.turn-act {
			display: none;
		}
		.rule {
			min-width: 8px;
		}
	}
	.rotate-notice {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 8px 10px;
		padding: 10px 12px;
		border-bottom: 1px solid var(--lamp-line);
		background: var(--lamp-soft);
		color: var(--ink);
	}
	.rn-icon {
		color: var(--lamp-fg);
		font-size: 14px;
	}
	.rn-text {
		flex: 1 1 200px;
		line-height: 1.5;
	}
	.rn-actions {
		display: flex;
		gap: 6px;
	}
</style>

<script>
	import { onMount, onDestroy, tick } from 'svelte';
	import { browser } from '$app/environment';
	import { goto, replaceState } from '$app/navigation';
	import { page } from '$app/state';
	import { renderTurn, stripAnsi, sliceVisible, visibleLength } from '$lib/ansi.js';
	import { ui, prefs, setFontSize, isTypingTarget } from '$lib/ui.svelte.js';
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
	const lengths = $derived(session.turns.map((t) => visibleLength(t.content)));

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

	// ---------- replay ----------
	const CHARS_PER_SECOND = 900;
	const SPEEDS = [1, 2, 4, 8];
	let replay = $state({ on: false, playing: false, upto: 0, chars: 0, speed: 1, follow: true });
	let raf = 0;
	let pauseUntil = 0;
	let lastFrame = 0;
	const reducedMotion = browser && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

	const typingHtml = $derived.by(() => {
		if (!replay.on) return '';
		const content = session.turns[replay.upto]?.content ?? '';
		return renderTurn(content.slice(0, sliceVisible(content, Math.floor(replay.chars))));
	});

	function startReplay() {
		replay = { on: true, playing: true, upto: 0, chars: 0, speed: replay.speed, follow: true };
		pauseUntil = 0;
		scrollEl?.scrollTo({ top: 0 });
		loop();
	}

	function stopReplay() {
		cancelAnimationFrame(raf);
		replay.on = false;
		replay.playing = false;
	}

	function togglePlay() {
		if (!replay.on) return startReplay();
		replay.playing = !replay.playing;
		if (replay.playing) loop();
	}

	function skipTurn() {
		if (!replay.on) return;
		replay.chars = lengths[replay.upto];
		pauseUntil = 0;
	}

	function loop() {
		cancelAnimationFrame(raf);
		lastFrame = performance.now();
		const step = (now) => {
			if (!replay.on || !replay.playing) return;
			const dt = Math.min(0.1, (now - lastFrame) / 1000);
			lastFrame = now;
			const total = lengths[replay.upto] ?? 0;
			if (now >= pauseUntil) {
				if (replay.chars < total) {
					replay.chars = reducedMotion ? total : replay.chars + CHARS_PER_SECOND * replay.speed * dt;
					if (replay.chars >= total) pauseUntil = now + (reducedMotion ? 1400 : 650) / replay.speed;
				} else if (replay.upto < session.turns.length - 1) {
					replay.upto += 1;
					replay.chars = 0;
					active = replay.upto;
				} else {
					replay.playing = false;
					notice = 'end of session';
					return;
				}
			}
			if (replay.follow) followBottom();
			raf = requestAnimationFrame(step);
		};
		raf = requestAnimationFrame(step);
	}

	function followBottom() {
		if (scrollEl) scrollEl.scrollTop = scrollEl.scrollHeight;
	}

	function onWheelOrTouch() {
		if (!replay.on || !scrollEl) return;
		requestAnimationFrame(() => {
			const gap = scrollEl.scrollHeight - scrollEl.clientHeight - scrollEl.scrollTop;
			replay.follow = gap < 80;
		});
	}

	// ---------- navigation ----------
	function turnEl(i) {
		return scrollEl?.querySelector(`#t-${i + 1}`);
	}

	function goToTurn(i, smooth = true) {
		if (replay.on) stopReplay();
		const clamped = Math.max(0, Math.min(session.turns.length - 1, i));
		const el = turnEl(clamped);
		if (!el || !scrollEl) return;
		active = clamped;
		scrollEl.scrollTo({ top: el.offsetTop - 12, behavior: smooth && !reducedMotion ? 'smooth' : 'auto' });
		syncHash(clamped);
	}

	let hashTimer;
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
		if (scrollTicking || replay.on) return;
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
			flash('copy failed');
		}
	}

	function copyTurnLink(i = active) {
		copy(`${location.origin}/s/${session.id}#t-${i + 1}`, `link to turn ${i + 1} copied`);
	}

	function copyTurn(i) {
		copy(stripAnsi(session.turns[i].content), `turn ${i + 1} copied`);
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
		else await frameEl?.requestFullscreen?.().catch(() => flash('fullscreen unavailable'));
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
			r: () => (replay.on ? stopReplay() : startReplay()),
			' ': () => (replay.on ? togglePlay() : null),
			c: () => copyTurnLink(),
			'[': () => near.prev && goto(`/s/${near.prev.id}`),
			']': () => near.next && goto(`/s/${near.next.id}`),
			Escape: () => {
				if (replay.on) stopReplay();
				else if (ui.focus) ui.focus = false;
			}
		}[k];
		if (!handled) return;
		if (k === ' ' && !replay.on) return;
		e.preventDefault();
		handled();
	}

	// Reset per-session state when navigating between sessions.
	let lastId = null;
	$effect(() => {
		const id = session.id;
		if (id === lastId) return;
		lastId = id;
		stopReplay();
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
		cancelAnimationFrame(raf);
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

	const visibleCount = $derived(replay.on ? replay.upto + 1 : session.turns.length);
</script>

{#snippet incident(ev)}
	<div class="event mono {ev.kind}">
		<span class="tag">{ev.label}</span>
		{#if ev.ts}<span class="when">{formatTime(ev.ts)}</span>{/if}
		{#if ev.actor}<span class="who">{ev.actor.toLowerCase()}</span>{/if}
		{#if ev.attempt}<span class="when">attempt {ev.attempt}</span>{/if}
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
	aria-label="Session transcript"
>
	<header class="bar">
		<div class="title">
			<span class="cat">{recordLabel(session)}</span>
			<span class="sep">/</span>
			<span class="models">{modelPair(session.models)}</span>
			<span class="facts">
				<span>{formatDate(session.start)}</span>
				<span>{session.turns.length} turns</span>
				<span>{formatTokens(session.tokens)} tokens</span>
				<span>{formatDuration(session.duration)}</span>
			</span>
		</div>

		<div class="tools">
			{#if notice}
				<span class="notice mono" role="status">{notice}</span>
			{/if}
			<div class="tool-group">
				<button class="btn" aria-pressed={prefs.wrap} onclick={() => (prefs.wrap = !prefs.wrap)} title="Wrap long lines (w)">
					wrap
				</button>
				<div class="font">
					<button class="icon-btn" onclick={() => setFontSize(prefs.fontSize - 1)} aria-label="Smaller text (-)">A−</button>
					<span class="mono size">{prefs.fontSize}</span>
					<button class="icon-btn" onclick={() => setFontSize(prefs.fontSize + 1)} aria-label="Larger text (+)">A+</button>
				</div>
			</div>
			<div class="tool-group">
				<button class="btn" aria-pressed={replay.on} onclick={() => (replay.on ? stopReplay() : startReplay())} title="Replay session (r)">
					{#if replay.on}
						<svg width="9" height="9" viewBox="0 0 10 10" fill="currentColor"><rect width="10" height="10" /></svg> stop
					{:else}
						<svg width="9" height="10" viewBox="0 0 9 10" fill="currentColor"><path d="M0 0l9 5-9 5z" /></svg> replay
					{/if}
				</button>
				<details class="menu">
					<summary class="icon-btn" aria-label="Download" title="Download">
						<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M8 2v8m-3.5-3.5L8 10l3.5-3.5M3 13h10" /></svg>
					</summary>
					<div class="menu-pop">
						<button onclick={downloadTxt}>plain text (.txt)</button>
						<a href="/data/s/{session.id}.json" download="{session.id}.json">raw data (.json)</a>
					</div>
				</details>
				<button class="icon-btn" onclick={() => copyTurnLink()} aria-label="Copy link to current turn (c)" title="Copy link to current turn (c)">
					<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M6.5 9.5l3-3M7 4.5l1-1a2.5 2.5 0 013.5 3.5l-1 1M9 11.5l-1 1A2.5 2.5 0 014.5 9l1-1" /></svg>
				</button>
			</div>
			<div class="tool-group">
				<button class="icon-btn" aria-pressed={ui.focus} onclick={toggleFocus} aria-label="Focus mode (f)" title="Focus mode (f)">
					{#if ui.focus}
						<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M6 2v4H2M10 2v4h4M6 14v-4H2M10 14v-4h4" /></svg>
					{:else}
						<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M2 6V2h4M14 6V2h-4M2 10v4h4M14 10v4h-4" /></svg>
					{/if}
				</button>
				<button class="icon-btn" aria-pressed={fullscreen} onclick={toggleFullscreen} aria-label="Fullscreen (Shift+F)" title="Fullscreen (Shift+F)">
					<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="2.5" y="3.5" width="11" height="9" /><path d="M5 6h2M5 6v2M11 10H9M11 10V8" /></svg>
				</button>
			</div>
		</div>
	</header>

	<div class="viewport">
		<div
			class="scroll"
			bind:this={scrollEl}
			onscroll={onScroll}
			onwheel={onWheelOrTouch}
			ontouchmove={onWheelOrTouch}
			role="region"
			aria-label="Transcript"
			tabindex="-1"
		>
			<div class="log ansi" class:wrap={prefs.wrap} class:replaying={replay.on}>
				<div class="boot mono">
					<div><span class="dim">session</span> {session.id}</div>
					<div class="dim">
						{session.start ?? 'unknown start'} · {session.turns.length} turns · {session.language}
						{#if session.template}· template {session.template}{/if}
					</div>
				</div>

				{#each session.turns.slice(0, visibleCount) as t, i (i)}
					{#each eventsBefore.slots[i] as ev, j (j)}
						{@render incident(ev)}
					{/each}
					<article class="turn {actorClass(t.actor)}" id="t-{i + 1}" class:current={i === active}>
						<header class="turn-head mono">
							<a class="n" href="#t-{i + 1}" onclick={(e) => { e.preventDefault(); goToTurn(i); }}>{String(i + 1).padStart(2, '0')}</a>
							<span class="who">{t.actor.toLowerCase()}</span>
							{#if t.model}<span class="model">@{t.model}</span>{/if}
							<span class="rule" aria-hidden="true"></span>
							<span class="tmeta">{turnMeta(t)}</span>
							<button class="turn-act" onclick={() => copyTurn(i)} title="Copy turn text">copy</button>
							<button class="turn-act" onclick={() => copyTurnLink(i)} title="Copy link to this turn">link</button>
						</header>
						{#if replay.on && i === replay.upto}
							<pre class="content">{@html typingHtml}<span class="cursor" aria-hidden="true">█</span></pre>
						{:else}
							<pre class="content">{@html rendered[i]}</pre>
						{/if}
					</article>
				{/each}

				{#if !replay.on || replay.upto === session.turns.length - 1}
					{#each eventsBefore.tail as ev, j (j)}
						{@render incident(ev)}
					{/each}
				{/if}

				{#if !replay.on}
					<footer class="eof mono">
						<div class="eof-rule"><span>end of record</span></div>
						<nav class="eof-nav">
							{#if near.prev}
								<a href="/s/{near.prev.id}"><span class="dim">newer</span> {recordLabel(near.prev)} · {modelPair(near.prev.models)}</a>
							{:else}<span></span>{/if}
							{#if near.next}
								<a href="/s/{near.next.id}">{recordLabel(near.next)} · {modelPair(near.next.models)} <span class="dim">older</span></a>
							{/if}
						</nav>
					</footer>
				{/if}
			</div>
		</div>

		{#if session.turns.length > 1}
			<nav class="rail" aria-label="Turns">
				{#each session.turns as t, i (i)}
					<button
						class="tick {actorClass(t.actor)}"
						class:on={i === active}
						class:pending={replay.on && i > replay.upto}
						onclick={() => goToTurn(i)}
						aria-label="Turn {i + 1}, {t.actor}"
						title="{i + 1} · {t.actor}"
					></button>
				{/each}
			</nav>
		{/if}

		{#if replay.on}
			<div class="replay mono" role="toolbar" aria-label="Replay controls">
				<span class="rec" class:paused={!replay.playing}></span>
				<span class="state">{replay.playing ? 'replaying' : 'paused'}</span>
				<span class="dim">turn {replay.upto + 1}/{session.turns.length}</span>
				<button class="btn" onclick={togglePlay}>{replay.playing ? 'pause' : 'resume'}</button>
				<button class="btn" onclick={skipTurn}>skip</button>
				<div class="speeds">
					{#each SPEEDS as s (s)}
						<button class="btn" aria-pressed={replay.speed === s} onclick={() => (replay.speed = s)}>{s}×</button>
					{/each}
				</div>
				<button class="btn" onclick={stopReplay}>exit</button>
			</div>
		{/if}
	</div>

	<div class="status mono">
		<span>turn {active + 1}/{session.turns.length}</span>
		<span class="hint">
			<span><kbd>j</kbd><kbd>k</kbd> turns</span>
			<span><kbd>f</kbd> focus</span>
			<span><kbd>r</kbd> replay</span>
			<span><kbd>?</kbd> all keys</span>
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
		background: var(--bg);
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
		min-height: 48px;
		padding: 8px 12px 8px 20px;
		border-bottom: 1px solid var(--line);
		flex-wrap: wrap;
	}

	.title {
		display: flex;
		align-items: baseline;
		gap: 8px;
		min-width: 0;
		flex-wrap: wrap;
	}
	.cat {
		color: var(--ink);
		font-weight: 500;
		font-size: 14px;
	}
	.sep {
		color: var(--faint);
	}
	.models {
		font-family: 'JetBrains Mono', monospace;
		font-size: 12px;
		color: var(--dim);
	}
	.facts {
		display: inline-flex;
		gap: 12px;
		margin-left: 8px;
		font-family: 'JetBrains Mono', monospace;
		font-size: 11px;
		color: var(--faint);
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
		font-family: 'JetBrains Mono', monospace;
		font-size: 11px;
		width: 26px;
	}
	.size {
		font-size: 11px;
		color: var(--faint);
		min-width: 18px;
		text-align: center;
	}
	.notice {
		font-size: 11px;
		color: var(--lamp);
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
		min-width: 170px;
		border: 1px solid var(--line-strong);
		background: var(--bg);
	}
	.menu-pop > * {
		padding: 9px 12px;
		background: none;
		border: 0;
		color: var(--dim);
		font-family: 'JetBrains Mono', monospace;
		font-size: 11.5px;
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
	.log.replaying {
		padding-bottom: 96px;
	}

	.boot {
		margin-bottom: 28px;
		font-size: 0.92em;
		line-height: 1.7;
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
		font-size: 11px;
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
		color: var(--actor);
		border-color: color-mix(in srgb, var(--actor) 45%, transparent);
	}
	.who {
		color: var(--actor);
		font-weight: 500;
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

	.cursor {
		color: var(--lamp);
		animation: blink 1s steps(1) infinite;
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
		font-size: 11.5px;
		line-height: 1.45;
		color: var(--dim);
	}
	.event.conditions {
		border-left-color: var(--line-strong);
		background: transparent;
		color: var(--faint);
	}
	.event .tag {
		letter-spacing: 0.08em;
		text-transform: uppercase;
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
		font-size: 11px;
	}
	.eof-rule {
		display: flex;
		align-items: center;
		gap: 12px;
		color: var(--faint);
		letter-spacing: 0.2em;
		text-transform: uppercase;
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
	.tick.pending::after {
		opacity: 0.3;
	}

	.replay {
		position: absolute;
		left: 50%;
		bottom: 16px;
		transform: translateX(-50%);
		z-index: 5;
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 6px 8px 6px 14px;
		border: 1px solid var(--line-strong);
		background: rgba(11, 11, 10, 0.94);
		font-size: 11px;
		white-space: nowrap;
	}
	.replay .btn {
		height: 24px;
		padding: 0 8px;
		font-size: 10.5px;
	}
	.speeds {
		display: flex;
		gap: 2px;
	}
	.rec {
		width: 6px;
		height: 6px;
		background: var(--danger);
		animation: blink 1.2s steps(1) infinite;
	}
	.rec.paused {
		animation: none;
		background: var(--faint);
	}
	.state {
		color: var(--ink);
	}

	.status {
		flex: none;
		display: flex;
		align-items: center;
		gap: 16px;
		height: 26px;
		padding: 0 20px;
		border-top: 1px solid var(--line);
		font-size: 10.5px;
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
		height: 15px;
		min-width: 15px;
		font-size: 9.5px;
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
		.replay {
			left: 8px;
			right: 8px;
			transform: none;
			overflow-x: auto;
		}
	}
</style>

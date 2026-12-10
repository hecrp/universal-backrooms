<script>
	import '../app.css';
	import { goto, afterNavigate, onNavigate } from '$app/navigation';
	import { page } from '$app/state';
	import SessionIndex from '$lib/components/SessionIndex.svelte';
	import Shortcuts from '$lib/components/Shortcuts.svelte';
	import AsciiField from '$lib/components/AsciiField.svelte';
	import { ui, prefs, persistPrefs, isTypingTarget, currentTheme, toggleTheme } from '$lib/ui.svelte.js';
	import { randomSession } from '$lib/sessions.js';

	let { children } = $props();

	const isHome = $derived(page.url.pathname === '/');
	const currentId = $derived(page.params.id ?? null);
	const theme = $derived(currentTheme());

	$effect(() => {
		prefs.wrap;
		prefs.fontSize;
		prefs.fx;
		prefs.theme;
		persistPrefs();
	});

	$effect(() => {
		document.documentElement.dataset.theme = theme;
		document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'day' ? '#ebe3c4' : '#0d0c09');
	});

	afterNavigate(() => {
		ui.drawer = false;
	});

	// Fade the main area out and the next page in. The topbar, the index and the nebula are left alone
	// (see the view-transition rules in app.css). Browsers without the API just swap the page.
	onNavigate((nav) => {
		if (!document.startViewTransition) return;
		if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
		if (nav.from?.url.pathname === nav.to?.url.pathname) return;
		return new Promise((resolve) => {
			document.startViewTransition(async () => {
				resolve();
				await nav.complete;
			});
		});
	});

	function enterRandom() {
		const pick = randomSession(currentId);
		if (pick) goto(`/s/${pick.id}`);
	}

	function focusSearch() {
		ui.focus = false;
		if (window.matchMedia('(max-width: 900px)').matches && !isHome) ui.drawer = true;
		requestAnimationFrame(() => document.getElementById('session-search')?.focus());
	}

	function onKeydown(e) {
		if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
			e.preventDefault();
			focusSearch();
			return;
		}
		if (e.key === 'Escape') {
			if (ui.shortcuts) ui.shortcuts = false;
			else if (ui.drawer) ui.drawer = false;
			else if (isTypingTarget(e.target)) /** @type {HTMLElement} */ (e.target).blur();
			return;
		}
		if (isTypingTarget(e.target) || e.metaKey || e.ctrlKey || e.altKey) return;
		if (e.key === '/') {
			e.preventDefault();
			focusSearch();
		} else if (e.key === '?') {
			ui.shortcuts = !ui.shortcuts;
		} else if (e.key === 'R') {
			enterRandom();
		} else if (e.key === 't') {
			toggleTheme();
		}
	}
</script>

<svelte:window onkeydown={onKeydown} />

<AsciiField {theme} animate={prefs.fx} />

<div class="shell" class:focus={ui.focus} class:home={isHome}>
	<header class="topbar">
		<button class="icon-btn menu" aria-label="Open index" onclick={() => (ui.drawer = !ui.drawer)}>
			<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3">
				<path d="M2 4h12M2 8h12M2 12h7" />
			</svg>
		</button>

		<a href="/" class="wordmark" class:fx-flicker={prefs.fx}>
			<span class="glyph ui" aria-hidden="true">▚</span>
			<span class="name"><span class="name-pre">The Universal{" "}</span>Backrooms</span>
			<span class="sub ui">machine dialogue, on record</span>
		</a>

		<nav class="nav ui">
			<button class="nav-link" onclick={enterRandom} title="Open a random session (Shift+R)">
				random <kbd>⇧R</kbd>
			</button>
			<a class="nav-link" href="/about" class:active={page.url.pathname === '/about'}>about</a>
			<div class="theme" role="group" aria-label="Theme (t)" title="Theme (t)">
				<button aria-pressed={theme === 'day'} onclick={() => (prefs.theme = 'day')}>day</button>
				<button aria-pressed={theme === 'night'} onclick={() => (prefs.theme = 'night')}>night</button>
			</div>
			<button class="nav-link keys" onclick={() => (ui.shortcuts = true)} aria-label="Keyboard shortcuts">
				<kbd>?</kbd>
			</button>
		</nav>
	</header>

	<div class="body">
		<aside class="sidebar" class:open={ui.drawer}>
			<SessionIndex activeId={currentId} />
		</aside>
		{#if ui.drawer}
			<button class="scrim" aria-label="Close index" onclick={() => (ui.drawer = false)}></button>
		{/if}
		<main class="main">
			{@render children()}
		</main>
	</div>
</div>

<Shortcuts />

<style>
	.shell {
		position: relative;
		z-index: 1;
		display: flex;
		flex-direction: column;
		height: 100dvh;
	}

	.topbar {
		flex: none;
		display: flex;
		align-items: center;
		gap: 14px;
		height: var(--topbar-h);
		padding: 0 14px 0 18px;
		border-bottom: 1px solid var(--line);
		background: var(--glass);
	}

	.menu {
		display: none;
		margin-left: -6px;
	}

	.wordmark {
		display: inline-flex;
		align-items: baseline;
		gap: 10px;
		color: var(--ink);
		text-decoration: none;
		min-width: 0;
	}
	.glyph {
		align-self: center;
		display: inline-grid;
		place-items: center;
		width: 22px;
		height: 22px;
		background: var(--lamp);
		color: var(--on-lamp);
		font-size: 11px;
	}
	.name {
		font-family: var(--f-serif);
		font-size: 21px;
		font-style: italic;
		font-weight: 400;
		font-variation-settings: 'opsz' 36;
		letter-spacing: -0.01em;
	}
	.sub {
		color: var(--faint);
		white-space: nowrap;
	}

	.nav {
		margin-left: auto;
		display: flex;
		align-items: center;
		gap: 2px;
	}

	.nav-link {
		display: inline-flex;
		align-items: center;
		gap: 7px;
		height: 26px;
		padding: 0 9px;
		background: none;
		border: 0;
		color: var(--dim);
		font: inherit;
		text-decoration: none;
		cursor: pointer;
		transition: color 0.12s, background-color 0.12s;
	}
	.nav-link:hover {
		color: var(--ink);
	}
	.nav-link.active {
		color: var(--on-lamp);
		background: var(--lamp);
	}
	.nav-link kbd {
		height: 16px;
	}
	.keys {
		padding: 0 4px;
	}

	.theme {
		display: inline-flex;
		margin: 0 6px;
		border: 1px solid var(--line-strong);
	}
	.theme button {
		height: 24px;
		padding: 0 9px;
		border: 0;
		background: none;
		color: var(--faint);
		font: inherit;
		cursor: pointer;
		transition: color 0.12s, background-color 0.12s;
	}
	.theme button:hover {
		color: var(--ink);
	}
	.theme button[aria-pressed='true'] {
		background: var(--ink);
		color: var(--bg);
	}

	.body {
		flex: 1;
		min-height: 0;
		display: flex;
		position: relative;
	}

	.sidebar {
		flex: none;
		width: var(--sidebar-w);
		border-right: 1px solid var(--line);
		min-height: 0;
		display: flex;
		flex-direction: column;
		background: var(--glass);
	}

	.main {
		flex: 1;
		min-width: 0;
		min-height: 0;
		display: flex;
		flex-direction: column;
	}

	.scrim {
		display: none;
	}

	.focus .topbar,
	.focus .sidebar {
		display: none;
	}

	@media (max-width: 1100px) {
		.sub {
			display: none;
		}
	}

	@media (max-width: 900px) {
		.menu {
			display: inline-grid;
		}
		.topbar {
			padding: 0 10px 0 14px;
			gap: 8px;
		}
		.nav-link kbd {
			display: none;
		}
		.theme {
			margin: 0 2px;
		}

		.sidebar {
			position: fixed;
			z-index: 40;
			top: 0;
			bottom: 0;
			left: 0;
			width: min(88vw, 380px);
			background: var(--bg);
			transform: translateX(-100%);
			transition: transform 0.22s ease;
		}
		.sidebar.open {
			transform: none;
		}

		.scrim {
			display: block;
			position: fixed;
			inset: 0;
			z-index: 30;
			border: 0;
			background: var(--scrim);
		}

		.home .body {
			flex-direction: column;
			overflow-y: auto;
		}
		.home .main {
			flex: none;
			order: -1;
		}
		.home .sidebar {
			position: static;
			transform: none;
			transition: none;
			width: auto;
			border-right: 0;
			border-top: 1px solid var(--line);
			height: 85dvh;
			flex: none;
			background: var(--glass);
		}
		.home .menu {
			display: none;
		}
	}

	@media (max-width: 560px) {
		.name-pre {
			display: none;
		}
	}

	@media (max-width: 480px) {
		.keys {
			display: none;
		}
	}
</style>

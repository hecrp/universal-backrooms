<script>
	import '../app.css';
	import { goto, afterNavigate } from '$app/navigation';
	import { page } from '$app/state';
	import SessionIndex from '$lib/components/SessionIndex.svelte';
	import Shortcuts from '$lib/components/Shortcuts.svelte';
	import { ui, prefs, persistPrefs, isTypingTarget } from '$lib/ui.svelte.js';
	import { randomSession } from '$lib/sessions.js';

	let { children } = $props();

	const isHome = $derived(page.url.pathname === '/');
	const currentId = $derived(page.params.id ?? null);

	$effect(() => {
		prefs.wrap;
		prefs.fontSize;
		prefs.fx;
		persistPrefs();
	});

	afterNavigate(() => {
		ui.drawer = false;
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
		}
	}
</script>

<svelte:window onkeydown={onKeydown} />

<div class="shell" class:focus={ui.focus} class:home={isHome}>
	<header class="topbar">
		<button
			class="icon-btn menu"
			aria-label="Open index"
			onclick={() => (ui.drawer = !ui.drawer)}
		>
			<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3">
				<path d="M2 4h12M2 8h12M2 12h7" />
			</svg>
		</button>

		<a href="/" class="wordmark mono" class:fx-flicker={prefs.fx}>
			<span class="lamp-dot" aria-hidden="true"></span>
			backrooms
		</a>

		<nav class="nav mono">
			<button class="nav-link" onclick={enterRandom} title="Open a random session (Shift+R)">random</button>
			<a class="nav-link" href="/about" class:active={page.url.pathname === '/about'}>about</a>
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
		display: flex;
		flex-direction: column;
		height: 100dvh;
	}

	.topbar {
		flex: none;
		display: flex;
		align-items: center;
		gap: 12px;
		height: var(--topbar-h);
		padding: 0 16px;
		border-bottom: 1px solid var(--line);
		background: var(--bg);
	}

	.menu {
		display: none;
		margin-left: -6px;
	}

	.wordmark {
		display: inline-flex;
		align-items: center;
		gap: 10px;
		color: var(--ink);
		text-decoration: none;
		font-size: 12px;
		font-weight: 500;
		letter-spacing: 0.32em;
		text-transform: uppercase;
	}

	.lamp-dot {
		width: 6px;
		height: 6px;
		background: var(--lamp);
		box-shadow: 0 0 12px rgba(201, 195, 154, 0.45);
	}

	.nav {
		margin-left: auto;
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.nav-link {
		padding: 6px 10px;
		background: none;
		border: 0;
		color: var(--dim);
		font: inherit;
		font-size: 11.5px;
		letter-spacing: 0.04em;
		text-decoration: none;
		cursor: pointer;
		transition: color 0.15s;
	}
	.nav-link:hover,
	.nav-link.active {
		color: var(--ink);
	}
	.keys {
		padding: 4px 6px;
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

	@media (max-width: 900px) {
		.menu {
			display: inline-grid;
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
			background: rgba(0, 0, 0, 0.6);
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
		}
		.home .menu {
			display: none;
		}
	}
</style>

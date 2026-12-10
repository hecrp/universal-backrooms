<script>
	import { ui } from '$lib/ui.svelte.js';

	const GROUPS = [
		{
			title: 'Anywhere',
			keys: [
				[['/'], 'search sessions'],
				[['⌘', 'K'], 'search sessions (anywhere)'],
				[['⇧', 'R'], 'open a random session'],
				[['t'], 'day / night'],
				[['?'], 'toggle this panel'],
				[['esc'], 'close / exit']
			]
		},
		{
			title: 'In a session',
			keys: [
				[['j'], 'next turn'],
				[['k'], 'previous turn'],
				[['g'], 'first turn'],
				[['⇧', 'G'], 'last turn'],
				[['['], 'previous session'],
				[[']'], 'next session'],
				[['c'], 'copy link to current turn']
			]
		},
		{
			title: 'Display',
			keys: [
				[['f'], 'focus mode'],
				[['⇧', 'F'], 'fullscreen'],
				[['w'], 'toggle line wrap'],
				[['+'], 'larger text'],
				[['-'], 'smaller text'],
				[['0'], 'reset text size']
			]
		}
	];
</script>

{#if ui.shortcuts}
	<div class="overlay" role="presentation" onclick={(e) => e.target === e.currentTarget && (ui.shortcuts = false)}>
		<div class="panel" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts">
			<header>
				<span class="title">Keyboard</span>
				<button class="icon-btn" aria-label="Close" onclick={() => (ui.shortcuts = false)}>
					<svg width="12" height="12" viewBox="0 0 12 12" stroke="currentColor" stroke-width="1.3"><path d="m2 2 8 8M10 2l-8 8" /></svg>
				</button>
			</header>
			<div class="grid">
				{#each GROUPS as group (group.title)}
					<section>
						<h3 class="ui">{group.title.toLowerCase()}</h3>
						<dl>
							{#each group.keys as [combo, desc] (desc)}
								<div>
									<dt>{#each combo as k (k)}<kbd>{k}</kbd>{/each}</dt>
									<dd>{desc}</dd>
								</div>
							{/each}
						</dl>
					</section>
				{/each}
			</div>
		</div>
	</div>
{/if}

<style>
	.overlay {
		position: fixed;
		inset: 0;
		z-index: 100;
		display: grid;
		place-items: center;
		padding: 24px;
		background: var(--scrim);
	}
	.panel {
		width: min(720px, 100%);
		max-height: 90dvh;
		overflow: auto;
		border: 1px solid var(--line-strong);
		background: var(--bg-raised);
		box-shadow: 6px 6px 0 var(--line-strong);
	}
	.title {
		font-size: 22px;
		font-style: italic;
		font-variation-settings: 'opsz' 24;
	}
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 10px 12px 10px 18px;
		border-bottom: 1px solid var(--line);
	}
	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
		gap: 24px;
		padding: 18px;
	}
	h3 {
		margin: 0 0 12px;
		padding-bottom: 6px;
		border-bottom: 1px solid var(--line);
		font-weight: 400;
		color: var(--faint);
	}
	dl {
		margin: 0;
		display: flex;
		flex-direction: column;
		gap: 7px;
	}
	dl div {
		display: flex;
		align-items: center;
		gap: 10px;
	}
	dt {
		display: flex;
		gap: 3px;
		min-width: 56px;
	}
	dd {
		margin: 0;
		color: var(--dim);
		font-size: 15px;
	}
</style>

<script>
	import { page } from '$app/state';
	import { t } from '$lib/i18n.svelte.js';
</script>

<svelte:head>
	<title>{page.status} — The Universal Backrooms</title>
</svelte:head>

<div class="err">
	<p class="code">{page.status}</p>
	<p class="msg">{page.status === 404 ? t('error.notFound') : page.error?.message}</p>
	<a class="ui" href="/">{t('error.back')}</a>
</div>

<style>
	.err {
		flex: 1;
		display: flex;
		flex-direction: column;
		justify-content: center;
		gap: 14px;
		padding: clamp(24px, 6vw, 88px);
	}
	.code {
		margin: 0;
		font-size: clamp(80px, 12vw, 180px);
		font-weight: 300;
		font-style: italic;
		font-variation-settings: 'opsz' 72;
		line-height: 0.9;
		letter-spacing: -0.04em;
		color: var(--ink);
	}
	.msg {
		margin: 0;
		font-size: 20px;
		color: var(--dim);
	}
	a {
		align-self: flex-start;
		margin-top: 12px;
		padding: 4px 8px;
		background: var(--lamp);
		color: var(--on-lamp);
		text-decoration: none;
	}
</style>

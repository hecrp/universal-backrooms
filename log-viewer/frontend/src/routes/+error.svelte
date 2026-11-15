<script>
	import { page } from '$app/state';
</script>

<svelte:head>
	<title>{page.status} — Backrooms</title>
</svelte:head>

<div class="err mono">
	<p class="code">{page.status}</p>
	<p>{page.status === 404 ? 'No record under this id.' : page.error?.message}</p>
	<a href="/">back to the index</a>
</div>

<style>
	.err {
		flex: 1;
		display: flex;
		flex-direction: column;
		justify-content: center;
		gap: 10px;
		padding: 56px;
		color: var(--dim);
		font-size: 13px;
	}
	.code {
		margin: 0;
		font-size: 40px;
		color: var(--ink);
	}
	p {
		margin: 0;
	}
	a {
		color: var(--lamp);
		text-decoration: none;
		margin-top: 12px;
	}
</style>

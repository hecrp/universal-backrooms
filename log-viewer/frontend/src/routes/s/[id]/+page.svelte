<script>
	import Terminal from '$lib/components/Terminal.svelte';
	import { stripAnsi } from '$lib/ansi.js';
	import { recordLabel, modelPair, formatDate } from '$lib/sessions.js';

	let { data } = $props();

	const s = $derived(data.session);
	const title = $derived(`${recordLabel(s)} · ${modelPair(s.models)} — The Universal Backrooms`);
	const description = $derived(
		`${s.turns.length} turns, ${formatDate(s.start)}. ` +
			stripAnsi(s.turns[0]?.content ?? '')
				.replace(/[^\p{L}\p{N}\p{P}\s]/gu, ' ')
				.replace(/\s+/g, ' ')
				.trim()
				.slice(0, 140)
	);
</script>

<svelte:head>
	<title>{title}</title>
	<meta name="description" content={description} />
	<meta property="og:title" content={title} />
	<meta property="og:description" content={description} />
	<meta property="og:type" content="article" />
	<meta name="twitter:card" content="summary" />
</svelte:head>

<Terminal session={s} />

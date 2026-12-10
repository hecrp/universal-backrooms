<script>
	import Terminal from '$lib/components/Terminal.svelte';
	import { stripAnsi } from '$lib/ansi.js';
	import { recordLabel, modelPair, formatDate } from '$lib/sessions.js';
	import { ogImage, pageUrl } from '$lib/site.js';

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
	<meta property="og:site_name" content="The Universal Backrooms" />
	<meta property="og:url" content={pageUrl(`/s/${s.id}`)} />
	<meta property="og:image" content={ogImage(s.id)} />
	<meta property="og:image:width" content="1200" />
	<meta property="og:image:height" content="630" />
	<meta property="og:image:alt" content="{recordLabel(s, 'en')} · {modelPair(s.models)}" />
	<meta name="twitter:card" content="summary_large_image" />
	<meta name="twitter:image" content={ogImage(s.id)} />
</svelte:head>

<Terminal session={s} />

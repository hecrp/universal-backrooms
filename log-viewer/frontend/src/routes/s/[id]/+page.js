import { error } from '@sveltejs/kit';
import { sessions, getSummary } from '$lib/sessions.js';

export const entries = () => sessions.map((s) => ({ id: s.id }));

export async function load({ params, fetch }) {
	if (!getSummary(params.id)) error(404, 'Session not found');
	const res = await fetch(`/data/s/${params.id}.json`);
	if (!res.ok) error(res.status, 'Session data unavailable');
	return { session: await res.json() };
}

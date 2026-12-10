import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

// Absolute site URL for share-image tags (Open Graph wants absolute URLs). SITE_URL wins; on Vercel the
// production domain is exposed at build time as VERCEL_PROJECT_PRODUCTION_URL. Empty means relative URLs.
const env = /** @type {any} */ (globalThis).process.env;
const siteUrl = (
	env.SITE_URL || (env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${env.VERCEL_PROJECT_PRODUCTION_URL}` : '')
).replace(/\/$/, '');

export default defineConfig({
	plugins: [sveltekit()],
	define: {
		'import.meta.env.VITE_SITE_URL': JSON.stringify(siteUrl)
	},
	server: {
		host: '127.0.0.1',
		port: 5173
	}
});

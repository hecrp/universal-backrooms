/** @type {import('tailwindcss').Config} */
export default {
	content: ['./src/**/*.{html,js,svelte,ts}'],
	theme: {
		extend: {
			colors: {
				void: 'var(--bg)',
				surface: 'var(--surface)',
				line: 'var(--line)',
				ink: 'var(--ink)',
				dim: 'var(--dim)',
				faint: 'var(--faint)',
				lamp: 'var(--lamp)'
			},
			fontFamily: {
				serif: ['"Newsreader Variable"', 'Georgia', 'serif'],
				ui: ['"Departure Mono"', 'ui-monospace', 'monospace'],
				mono: ['"JetBrains Mono"', 'ui-monospace', 'Menlo', 'monospace']
			}
		}
	},
	plugins: []
};

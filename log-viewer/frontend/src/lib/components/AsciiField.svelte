<script>
	import { onMount } from 'svelte';

	/**
	 * Ambient background: an ASCII nebula. Domain-warped fractal noise drifts, breathes and slowly
	 * turns around the centre of the screen, so the clouds travel everywhere. It is ordered-dithered with a 4×4 Bayer matrix onto a density ramp. Only cells whose glyph
	 * changes are redrawn, from a pre-rendered glyph atlas.
	 */
	let { theme = 'night', animate = true } = $props();

	const RAMP = ' .:-=+*#%@';
	const LEVELS = RAMP.length;
	const FONT_PX = 11;
	const CELL_H = 14;
	const FPS = 15;
	const SCALE = 28; // cells per noise unit: larger means broader, fewer clouds
	const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);

	let canvas = $state();
	let ctx;
	let atlas;
	let cw = 7;
	let cols = 0;
	let rows = 0;
	let dpr = 1;
	let levels = new Uint8Array(0);
	let raf = 0;
	let last = 0;
	let t0 = 0;
	let ready = false;
	const reduced = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

	// ---- value noise ----
	function hash(x, y) {
		let h = (x * 374761393 + y * 668265263) | 0;
		h = Math.imul(h ^ (h >>> 13), 1274126177);
		return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
	}
	function noise(x, y) {
		const xi = Math.floor(x);
		const yi = Math.floor(y);
		let u = x - xi;
		let v = y - yi;
		u = u * u * (3 - 2 * u);
		v = v * v * (3 - 2 * v);
		const a = hash(xi, yi);
		const b = hash(xi + 1, yi);
		const c = hash(xi, yi + 1);
		const d = hash(xi + 1, yi + 1);
		return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
	}
	function fbm(x, y, octaves) {
		let sum = 0;
		let amp = 0.5;
		let norm = 0;
		for (let i = 0; i < octaves; i++) {
			sum += amp * noise(x, y);
			norm += amp;
			// rotate a little between octaves so the lattice never lines up
			const nx = 1.6 * x + 1.2 * y + 17.3;
			y = -1.2 * x + 1.6 * y + 4.1;
			x = nx;
			amp *= 0.5;
		}
		return sum / norm;
	}

	function readColors() {
		const css = getComputedStyle(document.documentElement);
		return {
			rgb: css.getPropertyValue('--dither').trim() || '232, 207, 106',
			alpha: parseFloat(css.getPropertyValue('--dither-alpha')) || 0.2
		};
	}

	function buildAtlas() {
		const { rgb, alpha } = readColors();
		atlas = document.createElement('canvas');
		atlas.width = Math.ceil(cw * LEVELS * dpr);
		atlas.height = Math.ceil(CELL_H * dpr);
		const a = atlas.getContext('2d');
		a.scale(dpr, dpr);
		a.font = `${FONT_PX}px "Departure Mono", ui-monospace, monospace`;
		a.textBaseline = 'middle';
		for (let i = 1; i < LEVELS; i++) {
			const strength = 0.3 + 0.7 * (i / (LEVELS - 1));
			a.fillStyle = `rgba(${rgb}, ${(alpha * strength).toFixed(3)})`;
			a.fillText(RAMP[i], i * cw, CELL_H / 2 + 0.5);
		}
	}

	function resize() {
		if (!canvas) return;
		dpr = Math.min(2, window.devicePixelRatio || 1);
		const w = window.innerWidth;
		const h = window.innerHeight;
		canvas.width = Math.round(w * dpr);
		canvas.height = Math.round(h * dpr);
		canvas.style.width = `${w}px`;
		canvas.style.height = `${h}px`;
		ctx = canvas.getContext('2d');
		ctx.font = `${FONT_PX}px "Departure Mono", ui-monospace, monospace`;
		cw = Math.max(5, Math.round(ctx.measureText('M').width));
		cols = Math.ceil(w / cw);
		rows = Math.ceil(h / CELL_H);
		levels = new Uint8Array(cols * rows).fill(255);
		buildAtlas();
		ctx.setTransform(1, 0, 0, 1, 0, 0);
		ctx.clearRect(0, 0, canvas.width, canvas.height);
		draw(currentTime());
	}

	function currentTime() {
		return animate && !reduced ? (performance.now() - t0) / 1000 : 40;
	}

	function draw(t) {
		if (!ctx || !atlas) return;
		const aspect = CELL_H / cw;
		const sw = cw * dpr;
		const sh = CELL_H * dpr;
		const drift = t * 0.08;
		// The whole field turns slowly around the screen centre, and the warp strength breathes.
		const angle = t * 0.022;
		const cos = Math.cos(angle);
		const sin = Math.sin(angle);
		const cx = cols / SCALE / 2;
		const cy = (rows * aspect) / SCALE / 2;
		const warp = 2 + 0.9 * Math.sin(t * 0.15);
		const ripple = t * 1.2;

		for (let y = 0; y < rows; y++) {
			const py = (y * aspect) / SCALE;
			for (let x = 0; x < cols; x++) {
				const px = x / SCALE;
				const dx = px - cx;
				const dy = py - cy;
				const rx = cx + dx * cos - dy * sin;
				const ry = cy + dx * sin + dy * cos;
				// Warp the domain by another noise field: the clouds fold into themselves as they drift.
				const qx = fbm(rx + drift, ry - drift * 0.7 + 7.1, 2);
				const qy = fbm(rx - drift * 0.6 + 5.2, ry + drift * 0.5 + 1.3, 2);
				const n =
					fbm(rx + warp * qx - drift * 0.8, ry + warp * qy + drift * 0.4, 3) +
					0.035 * Math.sin(ripple + rx * 3 + ry * 2);

				const q = Math.min(LEVELS - 1, Math.max(0, (n - 0.36) * 2.2) * (LEVELS - 1));
				const base = Math.floor(q);
				const level = Math.min(LEVELS - 1, base + (q - base > BAYER[(y & 3) * 4 + (x & 3)] ? 1 : 0));

				const idx = y * cols + x;
				if (levels[idx] === level) continue;
				levels[idx] = level;
				const ox = Math.round(x * sw);
				const oy = Math.round(y * sh);
				ctx.clearRect(ox, oy, Math.ceil(sw), Math.ceil(sh));
				if (level) ctx.drawImage(atlas, level * sw, 0, sw, sh, ox, oy, sw, sh);
			}
		}
	}

	function frame(now) {
		raf = requestAnimationFrame(frame);
		if (document.hidden || now - last < 1000 / FPS) return;
		last = now;
		draw((now - t0) / 1000);
	}

	function start() {
		cancelAnimationFrame(raf);
		if (animate && !reduced) raf = requestAnimationFrame(frame);
		else draw(currentTime());
	}

	onMount(() => {
		t0 = performance.now() - 40000;
		const go = () => {
			ready = true;
			resize();
			start();
		};
		document.fonts?.load(`${FONT_PX}px "Departure Mono"`).then(go, go) ?? go();

		let resizeTimer;
		const onResize = () => {
			clearTimeout(resizeTimer);
			resizeTimer = setTimeout(resize, 120);
		};
		window.addEventListener('resize', onResize);
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(resizeTimer);
			window.removeEventListener('resize', onResize);
		};
	});

	// Theme or motion preference changed: recolour the atlas and repaint everything.
	$effect(() => {
		theme;
		animate;
		if (!ready) return;
		requestAnimationFrame(() => {
			buildAtlas();
			levels.fill(255);
			ctx?.clearRect(0, 0, canvas.width, canvas.height);
			start();
		});
	});
</script>

<canvas class="field" bind:this={canvas} aria-hidden="true"></canvas>

<style>
	.field {
		position: fixed;
		inset: 0;
		z-index: 0;
		pointer-events: none;
	}
</style>

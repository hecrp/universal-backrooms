import { AnsiUp } from 'ansi_up';

const ANSI_SOURCE = /\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*(?:\x07|\x1b\\)/.source;
const ANSI_PATTERN = new RegExp(ANSI_SOURCE, 'g');
const ANSI_AT = new RegExp(ANSI_SOURCE, 'y');

export function ansiToHtml(text) {
	const converter = new AnsiUp();
	converter.use_classes = true;
	converter.escape_html = true;
	converter.boldStyle = 'font-weight:700';
	converter.faintStyle = 'opacity:0.6';
	converter.italicStyle = 'font-style:italic';
	return converter.ansi_to_html(text ?? '');
}

const FENCE = /^[ \t]*(`{3,}|~{3,})[\w+-]*[ \t]*$/;

// Emphasis must wrap at least one letter and hug its content, so ASCII art like `*  ✦  *` is left alone.
const STRONG = /(?<![\p{L}\p{N}*])\*\*(?=\S)([^*\n]*?\p{L}[^*\n]*?)(?<=\S)\*\*(?![\p{L}\p{N}*])/gu;
const EM = /(?<![\p{L}\p{N}*\\])\*(?=[^\s*])([^*\n]*?\p{L}[^*\n]*?)(?<=[^\s*])\*(?![\p{L}\p{N}*])/gu;
const HEADING = /^(#{1,6})[ \t]+(?=.*\p{L})(.+)$/gmu;

// Shell prompts (`user@host:path$ cmd` and bare `$ cmd`) and boot-style `[ OK ]` tags.
// Prompt lines the model already coloured are left untouched.
const FULL_PROMPT = /^([ \t]*)([\w.-]+@[\w.-]+)(:)([^\s$#%>]*)([$#%>])((?:[ \t].*)?)$/gm;
const BARE_PROMPT = /^([ \t]*)(\$)([ \t]+\S.*)$/gm;

const STATUS_TAG = /^([ \t]*)(\[[ \t]*(OK|DONE|PASS|WARN|WARNING|ERR|ERROR|FAIL|FAILED|INFO)[ \t]*\])/gim;
const STATUS_COLOR = { ok: 32, done: 32, pass: 32, warn: 33, warning: 33, info: 36 };

function highlightPrompts(text) {
	return text
		.replace(
			STATUS_TAG,
			(match, ws, tag, word) => `${ws}\x1b[${STATUS_COLOR[word.toLowerCase()] ?? 31}m${tag}\x1b[39m`
		)
		.replace(FULL_PROMPT, (line, ws, who, colon, path, sym, cmd) =>
			line.includes('\x1b')
				? line
				: `${ws}\x1b[32m${who}\x1b[90m${colon}\x1b[34m${path}\x1b[90m${sym}\x1b[97m${cmd}\x1b[39m`
		)
		.replace(BARE_PROMPT, (line, ws, sym, cmd) =>
			line.includes('\x1b') ? line : `${ws}\x1b[90m${sym}\x1b[97m${cmd}\x1b[39m`
		);
}

function markdownToAnsi(text) {
	return text
		.replace(HEADING, '\x1b[1m$2\x1b[22m')
		.replace(STRONG, '\x1b[1m$1\x1b[22m')
		.replace(EM, '\x1b[3m$1\x1b[23m');
}

/**
 * Renders a turn: Markdown code fences become styled blocks (the ``` lines are hidden),
 * everything else is ANSI → HTML. An unclosed fence runs to the end of the text.
 */
export function renderTurn(text) {
	const segments = [];
	let buffer = [];
	let fence = null;

	const flush = (code) => {
		if (buffer.length || code) segments.push({ code, text: buffer.join('\n') });
		buffer = [];
	};

	for (const line of (text ?? '').split('\n')) {
		const m = line.match(FENCE);
		if (!fence && m) {
			flush(false);
			fence = m[1];
		} else if (fence && m && m[1][0] === fence[0] && m[1].length >= fence.length && line.trim() === m[1]) {
			flush(true);
			fence = null;
		} else {
			buffer.push(line);
		}
	}
	flush(!!fence);

	// Blocks carry their own margins, so drop the blank line that usually surrounds a fence.
	segments.forEach((s, i) => {
		if (s.code) return;
		if (segments[i - 1]?.code) s.text = s.text.replace(/^[ \t]*\n/, '');
		if (segments[i + 1]?.code) s.text = s.text.replace(/\n[ \t]*$/, '');
	});

	// Fences render as display:block, so segments are concatenated without separators.
	return segments
		.map((s) =>
			s.code
				? `<span class="fence">${ansiToHtml(highlightPrompts(s.text))}</span>`
				: ansiToHtml(markdownToAnsi(highlightPrompts(s.text)))
		)
		.join('');
}

export function stripAnsi(text) {
	return (text ?? '').replace(ANSI_PATTERN, '');
}

/**
 * Index just past the `visible`-th printable character, never splitting an escape sequence.
 * Used by replay to type content out progressively.
 */
export function sliceVisible(text, visible) {
	let shown = 0;
	let i = 0;
	while (i < text.length && shown < visible) {
		if (text[i] === '\x1b') {
			ANSI_AT.lastIndex = i;
			const m = ANSI_AT.exec(text);
			if (m) {
				i += m[0].length;
				continue;
			}
		}
		const code = text.codePointAt(i);
		i += code > 0xffff ? 2 : 1;
		shown++;
	}
	return i;
}

export function visibleLength(text) {
	return [...stripAnsi(text)].length;
}

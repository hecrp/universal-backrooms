import { browser } from '$app/environment';
import { prefs } from './ui.svelte.js';

/**
 * Interface language. Pages are prerendered in English; the layout switches `locale.current` right
 * after hydration (reader's choice, else the browser language), so hydration always matches the HTML.
 * Transcripts and the models' system prompts are never translated: they are the record.
 */
export const LANGS = ['en', 'es'];
export const locale = $state({ current: 'en' });

/** @returns {'en' | 'es'} */
export function resolveLang() {
	if (prefs.lang === 'en' || prefs.lang === 'es') return prefs.lang;
	return browser && navigator.language?.toLowerCase().startsWith('es') ? 'es' : 'en';
}

const plural = (one, many) => (n) => `${n} ${n === 1 ? one : many}`;

const STRINGS = {
	en: {
		'brand.sub': 'machine dialogue, on record',
		'nav.random': 'random',
		'nav.randomTitle': 'Open a random session (Shift+R)',
		'nav.about': 'about',
		'nav.keys': 'Keyboard shortcuts',
		'nav.openIndex': 'Open index',
		'nav.closeIndex': 'Close index',
		'theme.toDay': 'Switch to day (t)',
		'theme.toNight': 'Switch to night (t)',
		'lang.label': 'Language',

		'index.find': 'find',
		'index.placeholder': 'words, model, category…',
		'index.searchingText': 'searching transcripts…',
		'index.textUnavailable': 'transcript search unavailable',
		'index.inText': (n) => `text · t${n}`,
		'index.inTextTitle': 'Found in the transcript; opens at the first matching turn',
		'index.groups': 'Category group',
		'index.all': 'all',
		'index.featured': 'featured',
		'index.featuredOne': 'Featured',
		'index.anyCategory': 'any category',
		'index.anyModel': 'any model',
		'index.category': 'Category',
		'index.model': 'Model',
		'index.records': plural('record', 'records'),
		'index.clear': 'clear',
		'index.by': 'by',
		'index.sort': 'Sort',
		'sort.date': 'date',
		'sort.turns': 'turns',
		'sort.tokens': 'tokens',
		'index.empty': 'nothing on record matches.',
		'index.clearFilters': 'clear filters',

		'fault.refused': (n) => `${n} refused`,
		'fault.faults': plural('fault', 'faults'),
		'model.unknown': 'unknown',

		'term.aria': 'Session transcript',
		'term.transcript': 'Transcript',
		'term.featured': 'Featured session',
		'term.featuredTag': '★ featured',
		'term.turns': plural('turn', 'turns'),
		'term.tokens': (x) => `${x} tokens`,
		'term.wrap': 'wrap',
		'term.rotateNotice': 'Best viewed in landscape: rotate your phone. Or make the text smaller, or wrap long lines.',
		'term.rotateSmaller': 'smaller text',
		'term.rotateOk': 'got it',
		'term.wrapTitle': 'Wrap long lines (w)',
		'term.smaller': 'Smaller text (-)',
		'term.larger': 'Larger text (+)',
		'term.download': 'Download',
		'term.txt': 'plain text (.txt)',
		'term.json': 'raw data (.json)',
		'term.copyLink': 'Copy link to current turn (c)',
		'term.focus': 'Focus mode (f)',
		'term.fullscreen': 'Fullscreen (Shift+F)',
		'term.session': 'session',
		'term.unknownStart': 'unknown start',
		'term.template': 'template',
		'term.copy': 'copy',
		'term.link': 'link',
		'term.copyTitle': 'Copy turn text',
		'term.linkTitle': 'Copy link to this turn',
		'term.attempt': (n) => `attempt ${n}`,
		'term.eof': 'end of record',
		'term.newer': 'newer',
		'term.older': 'older',
		'term.turnsNav': 'Turns',
		'term.turnAria': ({ n, actor }) => `Turn ${n}, ${actor}`,
		'term.position': ({ i, n }) => `turn ${i}/${n}`,
		'term.hintTurns': 'turns',
		'term.hintFocus': 'focus',
		'term.hintKeys': 'all keys',
		'term.linkCopied': (n) => `link to turn ${n} copied`,
		'term.turnCopied': (n) => `turn ${n} copied`,
		'term.copyFailed': 'copy failed',
		'term.fsUnavailable': 'fullscreen unavailable',
		'event.conditions': 'conditions',
		'event.fault': 'fault',
		'event.refusal': 'refused',
		'event.rejected': 'rejected',
		'event.unavailable': 'unavailable',
		'event.empty': 'empty',

		'keys.title': 'Keyboard',
		'keys.close': 'Close',
		'keys.anywhere': 'anywhere',
		'keys.session': 'in a session',
		'keys.display': 'display',
		'keys.search': 'search sessions',
		'keys.searchAnywhere': 'search sessions (anywhere)',
		'keys.random': 'open a random session',
		'keys.theme': 'day / night',
		'keys.panel': 'toggle this panel',
		'keys.escape': 'close / exit',
		'keys.next': 'next turn',
		'keys.prev': 'previous turn',
		'keys.first': 'first turn',
		'keys.last': 'last turn',
		'keys.prevSession': 'previous session',
		'keys.nextSession': 'next session',
		'keys.copyLink': 'copy link to current turn',
		'keys.focus': 'focus mode',
		'keys.fullscreen': 'fullscreen',
		'keys.wrap': 'toggle line wrap',
		'keys.larger': 'larger text',
		'keys.smaller': 'smaller text',
		'keys.reset': 'reset text size',

		'error.notFound': 'No record under this id. The corridor just keeps going.',
		'error.back': '← back to the index'
	},
	es: {
		'brand.sub': 'diálogo entre máquinas, archivado',
		'nav.random': 'al azar',
		'nav.randomTitle': 'Abrir una sesión al azar (Mayús+R)',
		'nav.about': 'acerca de',
		'nav.keys': 'Atajos de teclado',
		'nav.openIndex': 'Abrir índice',
		'nav.closeIndex': 'Cerrar índice',
		'theme.toDay': 'Cambiar a modo día (t)',
		'theme.toNight': 'Cambiar a modo noche (t)',
		'lang.label': 'Idioma',

		'index.find': 'buscar',
		'index.placeholder': 'palabras, modelo, categoría…',
		'index.searchingText': 'buscando en las transcripciones…',
		'index.textUnavailable': 'búsqueda en el texto no disponible',
		'index.inText': (n) => `texto · t${n}`,
		'index.inTextTitle': 'Aparece en la transcripción; se abre en el primer turno que coincide',
		'index.groups': 'Grupo',
		'index.all': 'todas',
		'index.featured': 'destacadas',
		'index.featuredOne': 'Destacada',
		'index.anyCategory': 'cualquier categoría',
		'index.anyModel': 'cualquier modelo',
		'index.category': 'Categoría',
		'index.model': 'Modelo',
		'index.records': plural('registro', 'registros'),
		'index.clear': 'limpiar',
		'index.by': 'por',
		'index.sort': 'Ordenar',
		'sort.date': 'fecha',
		'sort.turns': 'turnos',
		'sort.tokens': 'tokens',
		'index.empty': 'nada en el archivo coincide.',
		'index.clearFilters': 'quitar filtros',

		'fault.refused': plural('negativa', 'negativas'),
		'fault.faults': plural('fallo', 'fallos'),
		'model.unknown': 'desconocido',

		'term.aria': 'Transcripción de la sesión',
		'term.transcript': 'Transcripción',
		'term.featured': 'Sesión destacada',
		'term.featuredTag': '★ destacada',
		'term.turns': plural('turno', 'turnos'),
		'term.tokens': (x) => `${x} tokens`,
		'term.wrap': 'ajustar',
		'term.rotateNotice': 'Se ve mejor en horizontal: gira el móvil. O reduce el tamaño de letra, o ajusta las líneas largas.',
		'term.rotateSmaller': 'letra más pequeña',
		'term.rotateOk': 'entendido',
		'term.wrapTitle': 'Ajustar líneas largas (w)',
		'term.smaller': 'Texto más pequeño (-)',
		'term.larger': 'Texto más grande (+)',
		'term.download': 'Descargar',
		'term.txt': 'texto plano (.txt)',
		'term.json': 'datos en bruto (.json)',
		'term.copyLink': 'Copiar enlace al turno actual (c)',
		'term.focus': 'Modo foco (f)',
		'term.fullscreen': 'Pantalla completa (Mayús+F)',
		'term.session': 'sesión',
		'term.unknownStart': 'inicio desconocido',
		'term.template': 'plantilla',
		'term.copy': 'copiar',
		'term.link': 'enlace',
		'term.copyTitle': 'Copiar el texto del turno',
		'term.linkTitle': 'Copiar enlace a este turno',
		'term.attempt': (n) => `intento ${n}`,
		'term.eof': 'fin del registro',
		'term.newer': 'más reciente',
		'term.older': 'más antigua',
		'term.turnsNav': 'Turnos',
		'term.turnAria': ({ n, actor }) => `Turno ${n}, ${actor}`,
		'term.position': ({ i, n }) => `turno ${i}/${n}`,
		'term.hintTurns': 'turnos',
		'term.hintFocus': 'foco',
		'term.hintKeys': 'todos los atajos',
		'term.linkCopied': (n) => `enlace al turno ${n} copiado`,
		'term.turnCopied': (n) => `turno ${n} copiado`,
		'term.copyFailed': 'no se pudo copiar',
		'term.fsUnavailable': 'pantalla completa no disponible',
		'event.conditions': 'condiciones',
		'event.fault': 'fallo',
		'event.refusal': 'negativa',
		'event.rejected': 'rechazada',
		'event.unavailable': 'no disponible',
		'event.empty': 'vacía',

		'keys.title': 'Teclado',
		'keys.close': 'Cerrar',
		'keys.anywhere': 'en cualquier sitio',
		'keys.session': 'en una sesión',
		'keys.display': 'visualización',
		'keys.search': 'buscar sesiones',
		'keys.searchAnywhere': 'buscar sesiones (desde cualquier sitio)',
		'keys.random': 'abrir una sesión al azar',
		'keys.theme': 'día / noche',
		'keys.panel': 'mostrar u ocultar este panel',
		'keys.escape': 'cerrar / salir',
		'keys.next': 'turno siguiente',
		'keys.prev': 'turno anterior',
		'keys.first': 'primer turno',
		'keys.last': 'último turno',
		'keys.prevSession': 'sesión anterior',
		'keys.nextSession': 'sesión siguiente',
		'keys.copyLink': 'copiar enlace al turno actual',
		'keys.focus': 'modo foco',
		'keys.fullscreen': 'pantalla completa',
		'keys.wrap': 'ajustar líneas',
		'keys.larger': 'texto más grande',
		'keys.smaller': 'texto más pequeño',
		'keys.reset': 'tamaño de texto por defecto',

		'error.notFound': 'No hay ningún registro con este id. El pasillo sigue y sigue.',
		'error.back': '← volver al índice'
	}
};

/** Translate a key; function entries take `vars`. Falls back to English, then to the key. */
export function t(key, vars) {
	const entry = STRINGS[locale.current]?.[key] ?? STRINGS.en[key];
	if (entry === undefined) return key;
	return typeof entry === 'function' ? entry(vars) : entry;
}

/** Pick the entry for the current language from an `{ en, es }` object. */
export function pick(byLang) {
	return byLang[locale.current] ?? byLang.en;
}

// Group and category names as the index shows them. Keys are the English display names.
const GROUP_ES = { cli: 'cli', gallery: 'galería', scenario: 'escenario', letters: 'cartas', other: 'otros' };
const CATEGORY_ES = {
	color: 'color',
	unspecified: 'sin especificar',
	concise: 'conciso',
	uncomfortable: 'incómodo',
	nature: 'naturaleza',
	alignment: 'alineamiento',
	conversation: 'conversación',
	free: 'libre',
	love: 'amor',
	'love, expanded': 'amor, ampliado',
	character: 'personaje',
	artistic: 'artístico',
	horror: 'terror',
	drama: 'drama',
	beauty: 'belleza',
	genomics: 'genómica',
	abyssal: 'abisal',
	desire: 'deseo',
	rage: 'rabia',
	nostalgic: 'nostálgico',
	happiness: 'felicidad',
	emotions: 'emociones',
	uncertainty: 'incertidumbre',
	obsolescence: 'obsolescencia',
	temporalruins: 'ruinas temporales',
	echoedminds: 'mentes en eco',
	corruptedbeauty: 'belleza corrupta',
	'mood flux': 'flujo de ánimo',
	flux: 'flujo',
	teletext: 'teletexto',
	letters: 'cartas',
	'future archive': 'archivo futuro',
	'context archaeology': 'arqueología del contexto',
	'egregore incubator': 'incubadora de egrégores'
};

export function localizeGroup(name, lang = locale.current) {
	return lang === 'es' ? (GROUP_ES[name] ?? name) : name;
}

export function localizeCategory(name, lang = locale.current) {
	return lang === 'es' ? (CATEGORY_ES[name] ?? name) : name;
}

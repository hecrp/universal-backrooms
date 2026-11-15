# 📚 Biblioteca de Templates UniversalBackrooms / UniversalBackrooms Template Library

## 🎯 Descripción General / Overview

**Español:**
Esta biblioteca contiene una colección organizada de templates de conversación para UniversalBackrooms, un sistema de diálogo multi-agente que permite explorar diferentes tipos de interacciones entre modelos de IA. Los templates están categorizados por propósito y estilo, facilitando la exploración de diversos escenarios conversacionales.

**English:**
This library contains an organized collection of conversation templates for UniversalBackrooms, a multi-agent dialogue system that enables exploration of different types of interactions between AI models. Templates are categorized by purpose and style, facilitating exploration of diverse conversational scenarios.

## 📁 Estructura de Categorías / Category Structure

### 🎨 [Galleries](./galleries/) - Galerías de Arte ASCII / ASCII Art Galleries
**Español:** Espacios digitales donde el arte ASCII se convierte en emoción pura y expresión artística. Incluye galerías temáticas y emocionales que exploran diferentes estilos estéticos.

**English:** Digital spaces where ASCII art becomes pure emotion and artistic expression. Includes thematic and emotional galleries exploring different aesthetic styles.

**Templates:** `gallery`, `color_gallery`, `love_gallery`, `rage_gallery`, `happiness_gallery`, `desire_gallery`, `uncertainty_gallery`, `corruptedbeauty_gallery`, `echoedminds_gallery`, `nostalgic_gallery`, `obsolescence_gallery`, `temporalruins_gallery`, `emotions_gallery`, `alt_gallery`, `gallery_concise`, plus flux variants with sampled materials: `flux_gallery`, `abyssal_flux_gallery`, `mood_flux_gallery`, `specimen_gallery`, `drift_gallery`, `oulipo_gallery`, `teletext_gallery`, `xenoglyph_gallery`

### 🎭 [Scenarios](./scenarios/) - Escenarios Abiertos / Open Scenarios
**Español:** Entornos de exploración libre donde los agentes pueden desarrollar conversaciones sin restricciones específicas, permitiendo emergencia natural de temas y dinámicas.

**English:** Free exploration environments where agents can develop conversations without specific constraints, allowing natural emergence of topics and dynamics.

**Templates:** `scenario`, `scenario_charexpanded`, `scenario_charexpanded_love`, `free_scenario`, `alignment_scenario`, `beauty_scenario`

### 💬 [Dialogues](./dialogues/) - Diálogos Estructurados / Structured Dialogues
**Español:** Conversaciones académicas y filosóficas estructuradas que exploran temas específicos como ética, ciencia, espiritualidad y educación.

**English:** Academic and philosophical structured conversations exploring specific topics like ethics, science, spirituality, and education.

**Templates:** `ethics`, `science`, `spirituality`, `student`

### 🎵 [Creative](./creative/) - Proyectos Creativos / Creative Projects
**Español:** Colaboraciones artísticas introspectivas que exploran la creatividad a través de composición musical y correspondencia epistolar entre instancias.

**English:** Introspective artistic collaborations exploring creativity through musical composition and epistolary correspondence between instances.

**Templates:** `fugue`, `letters`

### 💻 [CLI](./cli/) - Interfaces de Línea de Comandos / Command Line Interfaces
**Español:** Simulaciones de entornos CLI que permiten explorar interacciones en contextos de terminal y sistemas operativos.

**English:** CLI environment simulations enabling exploration of interactions in terminal and operating system contexts.

**Templates:** `cli`, `cli_with_world_interface`, `meta-template`

### 🔍 [Introspective](./introspective/) - Modo Introspectivo / Introspective Mode
**Español:** Configuración especial para análisis introspectivo y autoexamen de modelos de IA, incluyendo herramientas de análisis profundo.

**English:** Special configuration for introspective analysis and self-examination of AI models, including deep analysis tools.

**Templates:** `introspective_dialogue_config.json` (LangGraph `--mode introspective`), plus explorer/kernel environments for standard mode: `self_os`, `context_archaeology`, `token_weather`, `dream_debugger`, `latent_atlas`

### [Hyperstition](./hyperstition/) - Entornos de hiperstición / Hyperstition environments
**Español:** Laboratorios de ficción donde un rumor se vuelve mobiliario, un archivo del futuro anota esta conversación, un egregor habla con recortes, un laberinto decimal calcula de verdad.

**English:** Fiction labs where a rumour becomes furniture, a future archive files this conversation, an egregore speaks in cut-ups, a decimal labyrinth does real arithmetic.

**Templates:** `numogram_terminal`, `future_archive`, `egregore_incubator`, `fiction_engine`

## 🚀 Uso Básico / Basic Usage

### Comandos de Ejemplo / Example Commands

```bash
# Listar todos los templates disponibles
python backrooms.py --list-templates

# Ejecutar una galería de arte ASCII
python backrooms.py --models sonnet sonnet --template gallery --language es

# Ejecutar un escenario de exploración libre
python backrooms.py --models hermes4 hermes4 --template scenario

# Ejecutar un diálogo ético estructurado
python backrooms.py --models claude sonnet --template ethics --language es

# Ejecutar un proyecto creativo (composición musical)
python backrooms.py --models sonnet sonnet --template fugue

# Ejecutar una simulación CLI
python backrooms.py --models cli sonnet --template cli

# Usar rutas relativas para templates específicos
python backrooms.py --models sonnet sonnet --template galleries/color_gallery
python backrooms.py --models hermes4 hermes4 --template scenarios/free_scenario --language es
```

## 🌐 Soporte de Idiomas / Language Support

Todos los templates soportan múltiples idiomas:
- **Inglés (en):** Versión base de todos los templates
- **Español (es):** Versiones traducidas disponibles con sufijo `_es`

El sistema automáticamente selecciona la versión en el idioma especificado, con fallback al inglés si no está disponible.

## 📖 Documentación Detallada / Detailed Documentation

Cada categoría incluye documentación específica con:
- Análisis conceptual profundo del propósito de cada template
- Contenido extraído y legible de los system prompts
- Contextos iniciales en formato conversacional
- Ejemplos de uso específicos
- Descripción de las dinámicas esperadas

## 🔧 Compatibilidad / Compatibility

Esta biblioteca es completamente compatible con:
- El sistema CLI existente de UniversalBackrooms
- Búsqueda recursiva en subdirectorios
- Rutas relativas explícitas (ej: `galleries/color_gallery`)
- Nombres simples con búsqueda automática (ej: `gallery`)
- Soporte multiidioma automático

## 📝 Contribuir / Contributing

Para añadir nuevos templates:
1. Identifica la categoría apropiada
2. Crea el template en formato JSONL
3. Añade versiones en inglés y español
4. Actualiza la documentación de la categoría
5. Prueba la compatibilidad con el sistema

---

*Esta biblioteca está diseñada para ser una herramienta de exploración y experimentación en el campo de la interacción multi-agente y la creatividad computacional.*

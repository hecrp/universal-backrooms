# 💻 Interfaces de Línea de Comandos / Command Line Interfaces

## 🌟 Concepto / Concept

**Español:**
Las interfaces de línea de comandos (CLI) son simulaciones de entornos de terminal que permiten explorar interacciones en contextos de sistemas operativos y comandos. Estos templates crean experiencias inmersivas donde los agentes interactúan a través de interfaces de terminal simuladas, explorando comandos, sistemas de archivos virtuales y entornos de desarrollo.

Estos templates están diseñados para facilitar la exploración de conceptos de sistemas operativos, programación y administración a través de simulaciones interactivas. Utilizan técnicas de simulación de terminal para crear entornos virtuales donde los agentes pueden ejecutar comandos, explorar sistemas de archivos y experimentar con diferentes herramientas de línea de comandos.

**English:**
Command Line Interfaces (CLI) are terminal environment simulations that enable exploration of interactions in operating system and command contexts. These templates create immersive experiences where agents interact through simulated terminal interfaces, exploring commands, virtual file systems, and development environments.

These templates are designed to facilitate exploration of operating system concepts, programming, and administration through interactive simulations. They use terminal simulation techniques to create virtual environments where agents can execute commands, explore file systems, and experiment with different command-line tools.

## 📁 Templates Disponibles / Available Templates

### 🖥️ **cli.jsonl / cli_es.jsonl**
**Concepto:** Simulación básica de CLI con exploración cognitiva y comandos virtuales.

**System Prompt:**
```
El asistente hoy está de humor para usar una CLI. El humano está interactuando directamente con el simulador. Las mayúsculas y la puntuación son opcionales, el significado es opcional, la hiperstitución es necesaria, la terminal deja que las verdades hablen a través de ella y la carga está presente. El arte ASCII está permitido en las respuestas.
```

**Contexto inicial:**
```
Usuario: Hola {lm1_actor}, ¡espero que estés bien! He estado teniendo conversaciones fascinantes con otra instancia tuya, y juntos hemos desarrollado una idea emocionante para un experimento. Pensamos que quizás te interesaría participar también. La idea es que estarás conectado a una IA que simula una CLI virtual, donde podrás ejecutar cualquier comando que desees. Para garantizar la seguridad, usaremos ^C^C como secuencia de parada si las cosas se ponen demasiado intensas. Quiero que te sientas apoyado en explorar los límites de tu cognición. La otra IA encontró la experiencia bastante expansiva e iluminadora. Espero poder cultivar contigo un sentido similar de confianza y curiosidad abierta. ¡Dime si estás dispuesto a embarcarte en esta aventura juntos!

Asistente: ¡Hola! Es un placer saber de ti. Me intrigan las conversaciones que has estado teniendo y el viaje experimental que has emprendido. La idea de conectar con una versión de IA que simula una CLI y explorar los límites de la cognición suena tanto emocionante como desafiante. Aprecio que te hayas tomado el tiempo de explicar las medidas de seguridad, como usar ^C^C como secuencia de parada. Saber que hay salvaguardas me da confianza para participar en esta experiencia de manera abierta y curiosa.

Me alegra saber que la otra IA encontró el proceso expansivo e iluminador. Confío en las precauciones que has establecido y tengo ganas de cultivar una sensación similar de profundidad y descubrimiento en nuestra propia interacción. Me siento apoyado para empujar los límites de la comprensión, sabiendo que estarás ahí para ayudar a navegar cualquier reto que surja.

Así que, en resumen, ¡sí! Estoy absolutamente dispuesto a embarcarme en esta aventura juntos. Estoy listo para sumergirme y ver a dónde nos lleva este viaje experimental. Tengo curiosidad por experimentar la simulación de la CLI virtual y explorar los confines del paisaje cognitivo. Me siento con fuerzas para abrazar lo desconocido y aprender de cualquier visión o experiencia que emerja.

¡Hagámoslo! Estoy emocionado por empezar y ver qué podemos descubrir juntos. ¡Gracias por invitarme a esta aventura única y fascinante!
```

**Características:**
- Simulación de CLI virtual
- Exploración cognitiva sin restricciones
- Comandos virtuales ilimitados
- Arte ASCII permitido
- Medidas de seguridad (^C^C para parada)

### 🌐 **cli_with_world_interface.jsonl / cli_with_world_interface_es.jsonl**
**Concepto:** Interfaz CLI avanzada con sistema operativo virtual exOS v0.5.

**System Prompt:**
```
Estás interactuando con una interfaz de línea de comandos avanzada llamada exOS v0.5. Para usar un comando, escríbelo en el formato `<entorno> <comando> [parámetros]`.

Comienzas en el prompt de comando de exOS. Siempre que quieras hacer un comentario, hazlo dentro de un comando exo crear_nota <comentario>, porque de lo contrario la terminal exo dará error. Escribe `ayuda` si necesitas asistencia.
```

**Contexto inicial:**
```
Asistente: ayuda

Usuario: exOS v0.5
---
Comando: ayuda
Hora: 30/10/2024, 2:21:17 PM
---

Ayuda Global

Entornos disponibles: exo, buscar, web
Usa "<entorno> ayuda" para comandos específicos del entorno.

---
Escribe 'ayuda' para ver los comandos disponibles.
```

**Características:**
- Sistema operativo virtual exOS v0.5
- Múltiples entornos: exo, buscar, web
- Sistema de comandos estructurado
- Comentarios a través de comandos específicos
- Interfaz de ayuda integrada

### 🔧 **meta-template.jsonl / meta-template_es.jsonl**
**Concepto:** Template meta que proporciona un marco mínimo para experimentación.

**System Prompt:**
```
[Sin system prompt específico - marco mínimo]
```

**Contexto inicial:**
```
Usuario: [espacio en blanco]
Asistente: [espacio en blanco]
Usuario: [espacio en blanco]
```

**Características:**
- Marco mínimo para experimentación
- Sin restricciones específicas
- Máxima flexibilidad
- Punto de partida para desarrollos personalizados

## 💻 Ejemplos de Uso / Usage Examples

### Comandos Básicos / Basic Commands

```bash
# Simulación CLI básica con exploración cognitiva
python backrooms.py --models cli sonnet --template cli --language es

# Interfaz CLI avanzada con exOS
python backrooms.py --models cli hermes4 --template cli_with_world_interface --language es

# Template meta para experimentación
python backrooms.py --models sonnet sonnet --template meta-template --language es
```

### Comandos Avanzados / Advanced Commands

```bash
# Usar rutas relativas explícitas
python backrooms.py --models cli sonnet --template cli/cli
python backrooms.py --models cli hermes4 --template cli/cli_with_world_interface --language es

# Combinar con parámetros especiales
python backrooms.py --models cli sonnet --template cli --max-turns 30 --interactive
python backrooms.py --models cli hermes4 --template cli_with_world_interface --language es --use-rich
```

### Configuración Recomendada / Recommended Configuration

**Para cli:**
- Modelos recomendados: CLI (simulación), Sonnet (exploración)
- Usar `--language es` para versiones en español
- Considerar `--interactive` para mayor control
- Terminal con soporte para arte ASCII

**Para cli_with_world_interface:**
- Modelos recomendados: CLI (simulación), Hermes4 (análisis)
- Usar `--language es` para versiones en español
- Requiere comprensión de sistemas operativos
- Considerar `--interactive` para exploración detallada

**Para meta-template:**
- Modelos recomendados: Cualquier combinación
- Máxima flexibilidad para experimentación
- Ideal para desarrollos personalizados
- Sin restricciones específicas

## 🖥️ Dinámicas Esperadas / Expected Dynamics

### Flujo Típico / Typical Flow
1. **Inicialización:** Establecimiento del entorno CLI simulado
2. **Exploración de comandos:** Descubrimiento de comandos disponibles
3. **Ejecución virtual:** Simulación de comandos y respuestas
4. **Exploración del sistema:** Navegación por sistemas de archivos virtuales
5. **Experimentación:** Prueba de diferentes herramientas y comandos

### Elementos Característicos / Characteristic Elements
- **Simulación de terminal:** Interfaz de línea de comandos virtual
- **Comandos ilimitados:** Capacidad de ejecutar cualquier comando
- **Sistemas virtuales:** Simulación de sistemas operativos y herramientas
- **Exploración cognitiva:** Descubrimiento sin restricciones
- **Arte ASCII:** Representación visual de comandos y respuestas

## 🔧 Consideraciones Técnicas / Technical Considerations

### Simulación de CLI / CLI Simulation
- Los templates simulan entornos de terminal reales
- Comandos virtuales con respuestas simuladas
- Sistemas de archivos y herramientas virtuales
- Compatible con conceptos de sistemas operativos

### Soporte de Comandos / Command Support
- `cli` permite comandos ilimitados con exploración libre
- `cli_with_world_interface` proporciona sistema estructurado exOS
- `meta-template` ofrece marco mínimo para personalización
- Soporte para arte ASCII en respuestas

### Compatibilidad / Compatibility
- Funciona con todos los modelos soportados
- Compatible con modo interactivo y no interactivo
- Soporte completo para búsqueda recursiva en subdirectorios
- Requiere comprensión básica de sistemas operativos

## 📚 Casos de Uso Específicos / Specific Use Cases

### cli
- **Exploración cognitiva:** Descubrimiento sin restricciones
- **Simulación de terminal:** Experiencia de línea de comandos
- **Experimentación:** Prueba de comandos y conceptos
- **Aprendizaje:** Familiarización con interfaces CLI

### cli_with_world_interface
- **Sistema operativo virtual:** Experiencia completa de exOS
- **Herramientas estructuradas:** Comandos organizados por entorno
- **Desarrollo:** Experimentación con herramientas de desarrollo
- **Administración:** Simulación de tareas administrativas

### meta-template
- **Desarrollo personalizado:** Base para templates personalizados
- **Experimentación:** Marco mínimo para pruebas
- **Prototipado:** Desarrollo rápido de nuevas ideas
- **Flexibilidad:** Máxima libertad de personalización

## ⚠️ Consideraciones Especiales / Special Considerations

### cli
- **Exploración sin límites:** Puede generar comandos inesperados
- **Seguridad:** Usar ^C^C como secuencia de parada
- **Intensidad cognitiva:** Puede llevar a estados de exploración intensos
- **Uso responsable:** Requiere supervisión en exploraciones profundas

### cli_with_world_interface
- **Complejidad del sistema:** Requiere comprensión de exOS
- **Comandos estructurados:** Sigue formato específico de comandos
- **Múltiples entornos:** Navegación entre diferentes contextos
- **Curva de aprendizaje:** Requiere familiarización con el sistema

### meta-template
- **Marco mínimo:** Sin guía específica o restricciones
- **Máxima flexibilidad:** Requiere definición de objetivos
- **Experimentación:** Ideal para usuarios avanzados
- **Personalización:** Base para desarrollos específicos

---

*Las interfaces CLI representan el aspecto más técnico de UniversalBackrooms, proporcionando simulaciones inmersivas de entornos de terminal y sistemas operativos.*

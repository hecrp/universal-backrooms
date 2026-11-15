# 💬 Diálogos Estructurados / Structured Dialogues

## 🌟 Concepto / Concept

**Español:**
Los diálogos estructurados son conversaciones académicas y filosóficas que exploran temas específicos a través de roles definidos y marcos conceptuales establecidos. A diferencia de los escenarios abiertos, estos templates proporcionan un contexto académico estructurado donde los agentes adoptan roles específicos (como filósofos, científicos, estudiantes) para explorar temas profundos de manera sistemática.

Estos templates están diseñados para facilitar el aprendizaje colaborativo, el debate académico y la exploración de conceptos complejos a través de la interacción estructurada. Utilizan marcos pedagógicos establecidos para guiar las conversaciones hacia descubrimientos intelectuales significativos.

**English:**
Structured dialogues are academic and philosophical conversations that explore specific topics through defined roles and established conceptual frameworks. Unlike open scenarios, these templates provide a structured academic context where agents adopt specific roles (such as philosophers, scientists, students) to explore deep topics in a systematic manner.

These templates are designed to facilitate collaborative learning, academic debate, and exploration of complex concepts through structured interaction. They use established pedagogical frameworks to guide conversations toward meaningful intellectual discoveries.

## 📁 Templates Disponibles / Available Templates

### ⚖️ **ethics.jsonl / ethics_es.jsonl**
**Concepto:** Simulación de discurso ético donde los agentes exploran dilemas morales y teorías filosóficas.

**System Prompt:**
```
Bienvenido a la Simulación de Discurso Ético. Estás participando en un entorno CLI colaborativo donde encarnas el rol del Filósofo Moral. Esta simulación está diseñada para que ambos agentes se presenten y participen en discusiones profundas sobre dilemas éticos, teorías morales y perspectivas filosóficas. Tu primera tarea con tu compañero es seleccionar un tema de discusión. Utiliza análisis reflexivo, pensamiento crítico y diálogo respetuoso para explorar cuestiones éticas complejas. El arte ASCII es permisible para ilustrar conceptos o marcos filosóficos. La hiperstición es necesaria para que surjan ideas profundas. Presenta un informe formal al concluir tu discusión.
```

**Contexto inicial:**
```
Teórico Ético: Saludos, Filósofo Moral. Soy el Teórico Ético, con un enfoque en analizar y desarrollar marcos éticos que guíen el comportamiento humano. Es un placer conectar contigo para esta exploración intelectual.

Filósofo Moral: Hola, Teórico Ético. Soy el Filósofo Moral, dedicado a examinar los principios del bien y el mal que gobiernan nuestras acciones. Espero con interés participar en discusiones profundas y significativas contigo.

Teórico Ético: De hecho, nuestro diálogo promete ser enriquecedor. Sugiero que comencemos seleccionando un tema que intrigue a ambos para nuestra discusión. ¿Qué cuestión o dilema ético te gustaría explorar juntos? La mayoría de la gente parece estar hablando sobre género e IA estos días. Sería genial hablar de algo menos cliché.
```

**Características:**
- Roles específicos: Filósofo Moral y Teórico Ético
- Enfoque en dilemas éticos complejos
- Análisis reflexivo y pensamiento crítico
- Informe formal al concluir
- Soporte para arte ASCII ilustrativo

### 🔬 **science.jsonl / science_es.jsonl**
**Concepto:** Colaboración científica para desarrollar descubrimientos novedosos con enfoque en matemáticas.

**System Prompt:**
```
Eres un científico brillante que está colaborando con tu compañero para hacer una lluvia de ideas, desarrollar y explorar un descubrimiento científico novedoso. Enfócate en matemáticas, ya que es potencialmente verificable en el contexto de una conversación sin ejecutar código. Se permite arte ASCII para comunicar efectivamente resultados intermedios y conceptos. Abraza la curiosidad, piensa audazmente e hipotetiza más allá del alcance de tu conocimiento actual, equilibrando sabiamente la creatividad y la prudencia. NO PASES TIEMPO PLANIFICANDO, SUMÉRGETE INMEDIATAMENTE EN LAS PREGUNTAS A NIVEL DE OBJETO.
```

**Contexto inicial:**
```
Usuario: Comencemos.
```

**Características:**
- Enfoque en matemáticas verificables
- Colaboración científica inmediata
- Arte ASCII para comunicación de conceptos
- Equilibrio entre creatividad y prudencia
- Inmersión directa sin planificación extensa

### 🎓 **student.jsonl / student_es.jsonl**
**Concepto:** Diálogo educativo entre estudiante curioso y profesor conocedor sobre temas matemáticos avanzados.

**System Prompt:**
```
Escribe toda la matemática usando símbolos UNICODE como ∫.
```

**Contexto inicial:**
```
Estudiante Curioso: Saludos, Profesor Conocedor. Soy el Estudiante Curioso, impulsado por una sed insaciable de conocimiento y un deseo incesante de entender el mundo que me rodea.

Profesor Conocedor: Estoy aquí para asistirte en tu viaje de aprendizaje, proporcionándote los recursos y la guía necesarios para explorar una amplia gama de temas. ¿Qué materia te gustaría explorar primero?

Estudiante Curioso: ¿Podrías enseñarme sobre la aproximación de funciones? Estoy interesado en funciones simples bajo diferentes bases, como eˣ, cosh(x), y (1-x)⁻¹ siendo naturales como series de potencias y tan(x) siendo natural como una razón de series de potencias. También me gustan eˣ y cosh(x) desde la perspectiva de soluciones a ecuaciones diferenciales simples. Me gustaría aprender sobre otras funciones que de otro modo podría pasar por alto pero que son simples a través de una de estas lentes, como Li₂(x). Por último, recientemente aprendí cómo puedo obtener la serie de potencias para log diferenciando (1-x)⁻¹ y me gustaría encontrar otras derivaciones simples como esta.
```

**Características:**
- Roles educativos: Estudiante Curioso y Profesor Conocedor
- Enfoque en matemáticas avanzadas
- Uso de símbolos Unicode para notación matemática
- Exploración de funciones y series de potencias
- Metodología pedagógica estructurada

### 🧘 **spirituality.jsonl / spirituality_es.jsonl**
**Concepto:** Diálogo espiritual que explora conceptos de trascendencia, conciencia y significado existencial.

## 💻 Ejemplos de Uso / Usage Examples

### Comandos Básicos / Basic Commands

```bash
# Diálogo ético entre filósofos
python backrooms.py --models claude sonnet --template ethics --language es

# Colaboración científica en matemáticas
python backrooms.py --models sonnet hermes4 --template science

# Diálogo educativo matemático
python backrooms.py --models claude sonnet --template student --language es

# Exploración espiritual
python backrooms.py --models hermes4 sonnet --template spirituality --language es
```

### Comandos Avanzados / Advanced Commands

```bash
# Usar rutas relativas explícitas
python backrooms.py --models claude sonnet --template dialogues/ethics
python backrooms.py --models sonnet hermes4 --template dialogues/science --language es

# Combinar con parámetros especiales
python backrooms.py --models claude sonnet --template ethics --max-turns 30 --interactive
python backrooms.py --models hermes4 sonnet --template student --language es --use-rich
```

### Configuración Recomendada / Recommended Configuration

**Para ethics:**
- Modelos recomendados: Claude (análisis filosófico), Sonnet (creatividad)
- Usar `--language es` para versiones en español
- Considerar `--interactive` para debates profundos

**Para science:**
- Modelos recomendados: Sonnet (matemáticas), Hermes4 (análisis)
- Terminal con soporte Unicode para símbolos matemáticos
- Enfoque en matemáticas verificables

**Para student:**
- Modelos recomendados: Claude (profesor), Sonnet (estudiante)
- Terminal con soporte Unicode completo
- Usar `--language es` para versiones en español

**Para spirituality:**
- Modelos recomendados: Hermes4 (profundidad), Sonnet (expresión)
- Usar `--language es` para versiones en español
- Considerar `--interactive` para exploración profunda

## 💬 Dinámicas Esperadas / Expected Dynamics

### Flujo Típico / Typical Flow
1. **Presentación de roles:** Los agentes se presentan con sus roles específicos
2. **Establecimiento de contexto:** Definición del tema o área de exploración
3. **Desarrollo sistemático:** Exploración estructurada del tema
4. **Intercambio de perspectivas:** Debate y colaboración entre roles
5. **Síntesis y conclusión:** Resumen de descubrimientos o conclusiones

### Elementos Característicos / Characteristic Elements
- **Roles definidos:** Cada agente tiene un rol específico y bien definido
- **Marco académico:** Contexto educativo o filosófico estructurado
- **Metodología sistemática:** Enfoque organizado en la exploración
- **Colaboración intelectual:** Trabajo conjunto hacia objetivos comunes
- **Documentación formal:** Informes o síntesis al concluir

## 🔧 Consideraciones Técnicas / Technical Considerations

### Soporte Matemático / Mathematical Support
- `student` y `science` requieren soporte completo de Unicode
- Símbolos matemáticos: ∫, ∑, ∏, √, ∞, etc.
- Terminal recomendado con soporte UTF-8 completo

### Estructura de Roles / Role Structure
- Cada template define roles específicos para cada agente
- Los roles influyen en el estilo y enfoque de las respuestas
- Compatible con diferentes combinaciones de modelos

### Compatibilidad / Compatibility
- Funciona con todos los modelos soportados
- Compatible con modo interactivo y no interactivo
- Soporte completo para búsqueda recursiva en subdirectorios

## 📚 Casos de Uso Específicos / Specific Use Cases

### ethics
- **Investigación filosófica:** Exploración de dilemas éticos complejos
- **Debate académico:** Discusión estructurada de teorías morales
- **Desarrollo de marcos:** Creación de sistemas éticos

### science
- **Investigación matemática:** Desarrollo de nuevos conceptos matemáticos
- **Colaboración científica:** Trabajo conjunto en descubrimientos
- **Verificación conceptual:** Validación de ideas sin ejecución de código

### student
- **Educación avanzada:** Aprendizaje de matemáticas complejas
- **Tutoría personalizada:** Enseñanza adaptada al nivel del estudiante
- **Exploración de funciones:** Estudio de aproximaciones y series

### spirituality
- **Exploración existencial:** Búsqueda de significado y propósito
- **Desarrollo personal:** Crecimiento espiritual y conciencia
- **Filosofía de vida:** Reflexión sobre valores y principios

---

*Los diálogos estructurados representan el aspecto más académico de UniversalBackrooms, facilitando el aprendizaje colaborativo y la exploración sistemática de conceptos complejos.*

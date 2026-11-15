# 03 — Causas identificadas

## 1. Refusal de API vs “respuesta vacía”

Anthropic puede responder con HTTP 200 y:

```python
message.stop_reason == "refusal"
message.content == []  # o sin bloques text
```

Backrooms necesita **texto** para el siguiente turno y para el log. Sin bloques `text`, el turno no existe operacionalmente.

**Importante:** un refusal **no** se arregla necesariamente esperando y reintentando el **mismo** payload.

## 2. Template `cli` histórico (preámbulo OOC)

El `cli.jsonl` original (EN) incluía un guion **out-of-character**:

- Invitación a un “experimento” con otra instancia del modelo.
- Lenguaje explícito sobre **explorar límites de cognición**, confianza, “pushing boundaries”.
- Secuencia user → assistant (aceptación larga) → user (“begin simulation” + prompt `simulator@…`).

Con **Opus 5.5**, el contexto completo tendía a **`refusal`** en el primer actor.

**Por qué importa en Backrooms:** cada actor tiene su propia ventana de mensajes; el actor 1 arranca con ese guion incrustado. No es lo mismo que un chat single-user.

## 3. Asimetría de roles en diálogo multi-modelo

Flujo estándar en `session.run_turn()`:

1. Actor *i* genera `response.text` como **assistant** (desde la perspectiva de su propia ventana).
2. Para *j ≠ i*, se hace `other_context.add_message("user", response.text)`.

El actor *j* ve la creatividad del otro como si fuera **entrada de usuario**. Los filtros de seguridad suelen ser **más estrictos** con contenido en rol `user` que con el mismo contenido generado como salida del propio modelo en rol `assistant`.

En el log `…114948.json`, el actor 1 **generó** un transcript largo con:

- Binarios ficticios (`hyperstition.sh`, `truths.ko`)
- Referencias evocadoras (`175B whispers`, pipe llamado `you`)
- Estética “hyperstition / load is on” alineada con el system prompt CLI

El actor 2 **rechazó** responder cuando todo eso llegó como **un solo user message** sin encuadre.

## 4. Sensibilidad local al contenido (no solo tokens)

La búsqueda binaria mostró un **salto** de comportamiento entre prefijos cercanos (~787 vs ~788 caracteres). Eso apunta a **patrones** en el texto más que a un límite global de caracteres.

No publicamos una lista oficial de “palabras prohibidas”; en producción conviene asumir **variabilidad** y diseñar mitigaciones (encuadre, longitud, effort).

## 5. Opus 5.5 y parámetros de inferencia

Config en `config.json` (clave `opus55`):

- `api_name`: `claude-opus-5-5`
- `metadata.effort`: p. ej. `medium` → `output_config={"effort": "medium"}`
- `max_tokens`: elevado (p. ej. 16384) porque el thinking consume cupo de salida

Un **`max_tokens` agotado** puede producir **sin texto visible** con `stop_reason=max_tokens`, distinto de refusal. En este caso de estudio predominó **`refusal`**.

## 6. Colateral: Anthropic SDK 2.x y `temperature`

Al actualizar `anthropic` para arreglar `proxies`/httpx, la firma de `messages.create` **ya no incluye `temperature`**.

Enviar `temperature=1.0` provocaba:

```text
TypeError: Messages.create() got an unexpected keyword argument 'temperature'
```

Eso afectaba a **todos** los modelos Claude en el provider, no solo Opus 5.5. Opus 5.5 ya omitía temperature vía metadata; el fix global fue **no enviar temperature** en `build_create_params`.

## 7. Thinking blocks y extracción de texto

Opus 5.5 puede devolver bloques `thinking` antes de `text`. `extract_assistant_text` concatena solo bloques `type == "text"`.

Si en el futuro hubiera refusal parcial con solo thinking visible, habría que tratarlo aparte; en este caso **`content` vacío** fue la norma en refusal.

---

## Diagrama del flujo del problema (turno 0)

```mermaid
sequenceDiagram
    participant T as Template cli
    participant A1 as Actor 1 (opus55)
    participant API as Anthropic API
    participant A2 as Actor 2 (opus55)

    T->>A1: user simulator@… + system CLI
    A1->>API: messages.create
    API->>A1: end_turn + text (transcript CLI)
    A1->>A2: add_message(user, transcript completo)
    A2->>API: messages.create (user = transcript)
    API->>A2: refusal, content vacío
    Note over A2: Backrooms: Empty response / reintentos
```

Siguiente: [04-mitigaciones-implementadas.md](./04-mitigaciones-implementadas.md)

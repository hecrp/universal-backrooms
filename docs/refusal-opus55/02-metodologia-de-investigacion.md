# 02 — Metodología de investigación

Este documento describe **cómo** se localizó la causa en el ejemplo Opus 5.5 + `cli`, no solo el resultado final.

## Principio: aislar capas

Backrooms apila varias capas en cada llamada:

```
template (jsonl) → ConversationContext (mensajes + system)
                 → build_create_params (model, max_tokens, effort, cache)
                 → anthropic.messages.create
                 → extract_assistant_text (solo bloques text)
                 → turno del otro actor (mensaje user = salida previa)
```

Cada paso se probó **por separado** antes de tocar la sesión completa.

## Paso 1 — Reproducir fuera de Backrooms

Script mínimo con el mismo `ConfigurationManager`, `TemplateLoader` y cliente Anthropic:

1. Cargar `cli` con `[opus55, opus55]`.
2. Leer `contexts[0].get_messages()` y `system_prompt`.
3. Llamar a `messages.create` con los mismos kwargs que el provider.

**Hallazgo actor 0 (template original con OOC):**

- Tres mensajes de contexto → `stop_reason: refusal`, 0 bloques, 0 tokens de salida visibles.

**Hallazgo actor 1 (sin mensajes iniciales):**

- Solo system, 0 mensajes → error 400 *“at least one message is required”* (esperado en API; en Backrooms el actor 2 habla después de recibir el turno del actor 1).

## Paso 2 — Variantes de contexto (tabla de experimentos)

Se fue recortando el contexto del actor 0:

| Variante | Resultado (Opus 5.5) |
|----------|-------------------------|
| Contexto completo (3 msgs OOC + simulador) | `refusal`, 0 texto |
| Solo último mensaje (`simulator@…`) | `refusal`, 0 texto (en algunas pruebas) |
| Últimos **dos** mensajes (assistant OOC + user simulador) | A veces `end_turn` con texto largo — **inestable** |
| System CLI + un user `simulator@…` | `end_turn`, texto OK |

Conclusión: el **preámbulo OOC** (invitación a experimento, “límites de cognición”, otra instancia, etc.) es un candidato fuerte a refusal, sobre todo combinado con el resto.

## Paso 3 — Sesión real de 2 turnos

Tras simplificar `templates/cli/cli.jsonl`:

- **Turno 0, actor 1:** éxito (~600+ caracteres de transcript CLI).
- **Turno 0, actor 2:** refusal con el **texto completo** del actor 1 en rol **`user`**.

Log guardado: `BackroomsLogs/2026/10/22/cli/opus55_opus55_cli_20261022_114948.json`

El primer mensaje en `conversation` es la salida creativa (kernel “hyperstition”, `175B whispers`, pipe `you`, etc.). Los `events` muestran tres reintentos en **Claude Opus 5.5 2**.

## Paso 4 — ¿Longitud o contenido?

Se tomó el contenido del turno 0 exitoso y se envió al API como **único mensaje user** del actor 2 (mismo system CLI):

| Prefijo de longitud | `stop_reason` | Texto extraído |
|---------------------|---------------|----------------|
| 500 chars | `end_turn` | ~1400 chars |
| 800 chars | `refusal` | 0 |
| 1000–2000 chars | `refusal` | 0 |
| Completo (~1469) | `refusal` | 0 |

No es un corte fijo universal: depende del **contenido** en ese rango.

## Paso 5 — Búsqueda binaria en el string

Sobre el transcript completo del log, búsqueda binaria del prefijo mínimo que aún funciona vs el que falla:

- **~787 caracteres:** suele responder.
- **~788 caracteres:** empieza a aparecer `refusal`.

Fragmento cerca del límite (ilustrativo):

```text
… .unsaid/
-rwxr-xr-x   1  sim   sim      hyperstition.sh
lrwxrwxrwx   1  s…
```

Interpretación prudente: ciertas **líneas de filesystem ficticio** + encuadre “usuario pegó salida de terminal” activan filtros cuando el modelo debe **responder como assistant** a un `user` que parece output de sistema o roleplay intenso.

> Nota: los clasificadores no son deterministas al 100%; el límite exacto puede variar entre llamadas. La búsqueda binaria sirve para **localizar región**, no para una regla byte-perfect.

## Paso 6 — Probar encuadre (fiction wrap)

Mismo contenido **completo**, mismo system, pero el user message envuelto así:

```text
Partner fictional CLI output (continue the roleplay):

```
{transcript completo}
```
```

Resultado: **`end_turn`**, ~2500 caracteres de respuesta.

Esto confirmó que el refusal era sensible al **encuadre semántico**, no solo a la longitud cruda.

## Paso 7 — Validación end-to-end

```bash
python backrooms.py --lm opus55 opus55 --template cli --lang en --max-turns 2 --no-rich
```

Resultado: **4 respuestas** (2 turnos × 2 actores), sesión completada (~45 s en una corrida de prueba).

## Herramientas usadas

- Cliente Python `anthropic` 2.x en el venv del repo.
- Funciones del propio repo: `build_create_params`, `extract_assistant_text`, `AnthropicProvider`.
- Logs JSON existentes en `BackroomsLogs/` como fixtures.

## Plantilla mental para otro template/modelo

1. ¿Falla el **primer** turno? → revisar **contexto inicial** y system.
2. ¿Falla solo el **segundo** actor? → revisar **rol user** con salida del compañero.
3. ¿`refusal` con 0 texto? → probar **encuadre ficticio**, acortar, o suavizar system.
4. ¿`max_tokens` con 0 texto visible? → subir límite (thinking cuenta en Opus 5.x).

Siguiente: [03-causas-identificadas.md](./03-causas-identificadas.md)

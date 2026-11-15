# 01 — Síntoma y confusión inicial

## Qué reportó el usuario

Al ejecutar:

```bash
python backrooms.py --lm opus55 opus55 --template cli --lang en --max-turns 20
```

La sesión arrancaba (provider inicializado, template cargado) y fallaba enseguida:

```
ValueError: Empty response from Anthropic API
```

Con reintentos (`Retrying in 1.0s`, `2.1s…`) hasta interrupción manual. Resumen: **0 turnos**, **0 tokens** facturados en el intento inicial; en un intento posterior, **1 turno** y luego fallo en el segundo actor.

## Qué NO era (hipótesis descartadas rápido)

| Hipótesis | Por qué se descartó o quedó secundaria |
|-----------|----------------------------------------|
| API key inválida | Otros modelos / smoke tests con la misma key respondían |
| Template no encontrado | El loader resuelve `cli` → `templates/cli/cli.jsonl`; el dry-run del CLI es más estricto que el runtime |
| Prompt caching corrupto | Mismo refusal con `enable_caching=True` y `False` |
| Solo `max_tokens` bajo | En los refusal del caso, `stop_reason` era **`refusal`**, no `max_tokens` |

## Qué era en realidad

La API de Anthropic devolvía una respuesta **válida** cuyo cuerpo útil para Backrooms estaba vacío:

- `message.content` → lista vacía **o** sin bloques `type: "text"`
- `stop_reason` → **`refusal`**
- `usage.output_tokens` → a menudo **0**

El código en `anthropic_provider.py` comprobaba `if not message.content` o, tras el arreglo posterior, `if not extract_assistant_text(...).strip()`, y lanzaba **Empty response**. Eso es correcto como *detección de “no hay texto usable”*, pero **engañoso como diagnóstico**: no era un timeout ni un JSON roto, sino una **negativa explícita del modelo/política**.

## Relación con Opus 5.5

Opus 5.5 (`claude-opus-5-5`) usa *adaptive thinking* siempre activo y parámetros distintos a Opus 4.x (sin `temperature` en SDK 2.x, control vía `output_config.effort`, etc.). Las políticas de contenido pueden reaccionar distinto según:

- **Rol del mensaje** (`user` vs `assistant`)
- **Encuadre** (meta-OOC, “explorar límites de cognición”, simulación de shell)
- **Longitud y densidad** del transcript simulado

Por eso el mismo template **`cli`** pudo funcionar razonablemente con **Opus 4.7** en logs históricos y fallar con **Opus 5.5** sin cambiar la clave API.

## Señales en logs de Backrooms

En `events` del JSON de sesión:

```json
{
  "error_type": "ValueError",
  "error_msg": "Empty response from Anthropic API",
  "details": { "attempt": 1, "actor": "Claude Opus 5.5 2" }
}
```

Tras mejorar mensajes de error, el texto pasa a mencionar **`stop_reason=refusal`**, lo cual orienta mucho mejor la depuración.

## Lección

Tratar **“respuesta vacía”** y **“refusal”** como categorías distintas en observabilidad:

1. Registrar `stop_reason` siempre.
2. Diferenciar `refusal`, `max_tokens`, `end_turn` en métricas y en UI de reintento.
3. No asumir que reintentar con backoff arregla un **refusal** de contenido (salvo que cambies el prompt o el encuadre).

Siguiente: [02-metodologia-de-investigacion.md](./02-metodologia-de-investigacion.md)

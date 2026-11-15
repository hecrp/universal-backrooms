# Refusal en Anthropic (caso Opus 5.5 + template CLI)

Documentación del incidente y la investigación realizada al integrar **Claude Opus 5.5** (`claude-opus-5-5`) en Universal Backrooms con el template **`cli`** en inglés.

El síntoma visible en logs era `Empty response from Anthropic API`. La causa real, en la mayoría de los casos, fue **`stop_reason=refusal`** con **cero bloques de texto** en la respuesta — no un fallo de red ni un SDK roto.

## Índice

| Documento | Contenido |
|-----------|-----------|
| [01-sintoma-y-confusion-inicial.md](./01-sintoma-y-confusion-inicial.md) | Qué vio el usuario, qué significaba en la API, falsos positivos |
| [02-metodologia-de-investigacion.md](./02-metodologia-de-investigacion.md) | Reproducción, A/B de modelos, búsqueda binaria, aislamiento de variables |
| [03-causas-identificadas.md](./03-causas-identificadas.md) | OOC, rol `user` vs `assistant`, contenido concreto, SDK 2.x |
| [04-mitigaciones-implementadas.md](./04-mitigaciones-implementadas.md) | Cambios en template, provider, config y código de referencia |
| [05-como-reproducir-y-validar.md](./05-como-reproducir-y-validar.md) | Comandos, scripts mentales, checklist antes de una sesión larga |
| [06-limitaciones-y-trabajo-futuro.md](./06-limitaciones-y-trabajo-futuro.md) | Qué no garantiza el fix, alternativas, ideas de mejora |

## Resumen ejecutivo

1. **Opus 5.5** puede devolver HTTP 200 con `content: []` y `stop_reason: "refusal"`. El motor Backrooms lo interpretaba como “respuesta vacía” y reintentaba sin éxito.
2. El **template `cli` clásico** (preámbulo OOC + “explorar límites de cognición”) disparaba refusal en el **primer turno** del actor 1.
3. Tras arreglar el arranque, el **segundo actor** recibía la salida CLI del primero como mensaje **`user`**. Transcripts largos o con ciertas líneas (p. ej. `hyperstition.sh`, `.unsaid/`) volvían a provocar refusal.
4. **Mitigación que funcionó:** simplificar el kickoff del template + **reintento con “fiction wrap”** (marcar el turno del compañero como transcript ficticio en un bloque ```).
5. Problema **colateral** descubierto en la misma sesión: **Anthropic SDK 2.x** ya no acepta `temperature` en `messages.create`; había que dejar de enviarlo.

## Artefactos del ejemplo

- Log de sesión fallida (turno 0 OK, actor 2 en refusal):  
  `BackroomsLogs/2026/10/22/cli/opus55_opus55_cli_20261022_114948.json`
- Template actual (EN): `templates/cli/cli.jsonl`
- Lógica de mitigación: `backrooms/providers/anthropic_params.py`, `backrooms/providers/anthropic_provider.py`

## Cuándo leer esto

- Integras un modelo nuevo de Anthropic con *adaptive thinking* o políticas más estrictas.
- Diseñas templates con roleplay, “jailbreak” meta, o simulación de terminal entre dos instancias del mismo modelo.
- Ves `Empty response from Anthropic API` en Backrooms y quieres distinguir refusal de `max_tokens` agotado por thinking.

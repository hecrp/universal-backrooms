# 06 — Limitaciones y trabajo futuro

## Limitaciones del fix actual

### 1. Fiction wrap no es garantía

Funcionó en el fixture del log `…114948.json` y en la sesión de 2 turnos end-to-end, pero:

- Anthropic puede cambiar clasificadores.
- Algunos refusals pueden persistir **incluso** con wrap.
- El wrap **aumenta tokens** de entrada en el reintento.

### 2. Solo reencuadra el último mensaje `user`

`message_variants_for_refusal` no reescribe historial completo ni system prompt. Si el refusal viene de **system + primer user** en actor 1, hay que arreglar el **template**, no confiar en el wrap.

### 3. Un intento de variante por llamada

Flujo: original → wrapped → si sigue refusal, error. No hay cadena de estrategias (resumir, truncar, cambiar effort dinámicamente).

### 4. Templates no unificados por idioma

`cli.jsonl` (EN) se simplificó; `cli_es.jsonl` puede seguir con OOC distinto. Misma clase de problemas posible con Opus 5.5.

### 5. Observabilidad

Los logs de Backrooms no guardan hoy:

- `stop_reason` por turno
- Si la respuesta usó variante **wrapped** vs original

Añadirlo facilitaría auditar refusals en batch.

### 6. Batch API

El fiction wrap está en `AnthropicProvider` de sesión interactiva. Ejecuciones **batch** pueden necesitar la misma lógica en su executor si se observan refusals allí.

---

## Alternativas si el refusal es inaceptable para un experimento

| Estrategia | Pros | Contras |
|------------|------|---------|
| Mezclar modelos (`opus55` + `opus47`) | Rompe simetría pero puede reducir doble filtro | Comportamiento distinto entre actores |
| Template menos “hyperstition” | Menos triggers | Cambia el espíritu del backroom |
| `effort: low` | Menos thinking, a veces menos fricción | Respuestas más cortas/planas |
| Intervención humana `--interactive` | Recuperar sesión | Manual |
| Post-procesar salida del compañero antes de `add_message` | Control fino | Acopla lógica a template; riesgo de censura accidental |

---

## Ideas de mejora en el código

1. **Telemetría:** log struct `{ stop_reason, variant: "raw"|"fiction_wrap", model }`.
2. **Política por template:** metadata en jsonl `refusal_mitigation: fiction_wrap | none`.
3. **Tercera variante:** truncado inteligente (últimos N chars + “[truncated]”) solo tras doble refusal.
4. **Tests de regresión** con transcript fixture committed (sin API key): mock del client; un test de integración opcional marcado `live`.
5. **Documentar** en README principal enlace a `docs/refusal-opus55/`.

---

## Referencias externas (Opus 5.5)

- Model ID: `claude-opus-5-5`
- Migración Opus 5.5: adaptive thinking, `output_config.effort`, sin `temperature` en requests nuevos
- Docs: [Claude Opus 5.5 overview](https://platform.claude.com/docs/en/models/opus-5-5/overview) y guía de migración en platform.claude.com

---

Volver al índice: [README.md](./README.md)

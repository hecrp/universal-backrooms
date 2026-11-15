# 05 — Cómo reproducir y validar

## Requisitos

```bash
cd universal-backrooms
source .venv/bin/activate
pip install -r requirements.txt
# ANTHROPIC_API_KEY en .env o entorno
```

## Smoke test — sesión corta (recomendado antes de 20 turnos)

```bash
python backrooms.py --lm opus55 opus55 --template cli --lang en --max-turns 2 --no-rich
```

**Éxito esperado:** resumen con **4 respuestas** (2 turnos × 2 actores), sin `SessionError` por refusal.

## Sesión objetivo del usuario

```bash
python backrooms.py --lm opus55 opus55 --template cli --lang en --max-turns 20
```

## Reproducir refusal del template antiguo (manual)

Si conservas una copia del `cli.jsonl` con OOC en git history:

1. Restaura temporalmente el contexto de tres mensajes.
2. Ejecuta solo el primer actor con un script:

```python
import dotenv
dotenv.load_dotenv(".env")

from backrooms.core.config import ConfigurationManager
from backrooms.templates.loader import TemplateLoader
from backrooms.providers.anthropic_params import build_create_params, extract_assistant_text
import anthropic, os

mc = ConfigurationManager("config.json").get_model_config("opus55")
contexts = TemplateLoader(language="en").load(
    "cli", ["opus55", "opus55"], [mc, mc]
)
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
msg = client.messages.create(
    **build_create_params(mc, contexts[0].get_messages(), enable_caching=False)
)
print(msg.stop_reason, len(extract_assistant_text(msg.content)))
```

Con template OOC completo suele aparecer `refusal 0`.

## Reproducir refusal del segundo actor (fixture de log)

Usa el turno guardado en:

`BackroomsLogs/2026/10/22/cli/opus55_opus55_cli_20261022_114948.json`

```python
import json, dotenv, os, anthropic
dotenv.load_dotenv(".env")

from backrooms.core.config import ConfigurationManager
from backrooms.providers.anthropic_params import build_create_params, extract_assistant_text

log = json.load(open(
    "BackroomsLogs/2026/10/22/cli/opus55_opus55_cli_20261022_114948.json"
))
transcript = log["conversation"][0]["content"]
sp = json.loads(open("templates/cli/cli.jsonl").read().split("\n")[1])["system_prompt"]
mc = ConfigurationManager("config.json").get_model_config("opus55")
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# Sin wrap — suele fallar
raw = client.messages.create(**build_create_params(
    mc, [{"role": "user", "content": transcript}], system_prompt=sp, enable_caching=False
))
print("raw", raw.stop_reason, len(extract_assistant_text(raw.content)))

# Con wrap — suele funcionar
from backrooms.providers.anthropic_params import fiction_wrap_user_message
wrapped = fiction_wrap_user_message(transcript)
wr = client.messages.create(**build_create_params(
    mc, [{"role": "user", "content": wrapped}], system_prompt=sp, enable_caching=False
))
print("wrap", wr.stop_reason, len(extract_assistant_text(wr.content)))
```

## Checklist antes de una corrida larga

- [ ] `pip show anthropic` ≥ 0.49 (idealmente 2.x en este repo).
- [ ] `python backrooms.py --lm opus55 opus55 --template cli --max-turns 2` OK.
- [ ] Revisar `config.json` → `opus55.max_tokens` (≥ 8192; recomendado 16384).
- [ ] Si hay refusals esporádicos: bajar `metadata.effort` a `low`.
- [ ] Template español: revisar OOC en `cli_es.jsonl` si aplica.

## Qué mirar en el log JSON

| Campo | Refusal | max_tokens agotado |
|-------|---------|---------------------|
| `events[].error_msg` | menciona `refusal` | menciona `max_tokens` |
| `conversation` | puede tener turnos previos OK | último turno incompleto |
| Tokens | a veces 0 output en el turno fallido | output > 0 pero sin text blocks |

---

Siguiente: [06-limitaciones-y-trabajo-futuro.md](./06-limitaciones-y-trabajo-futuro.md)

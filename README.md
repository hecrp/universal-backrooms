# Backrooms

Autonomous AI conversation engine. Generate multi-turn dialogues between language models with structured logging and batch execution support.

## Requirements

- Python 3.10+
- API keys for desired providers (Anthropic, OpenAI)
- Optional: Ollama for local models

## Installation

```bash
git clone https://github.com/hecrp/universal-backrooms.git
cd universal-backrooms
pip install -r requirements.txt
```

## Configuration

### API Keys

Set environment variables or create a `.env` file:

```bash
# Required for Claude models (opus, opus45, opus46, opus47, opus55, sonnet, sonnet55, haiku, haiku55)
export ANTHROPIC_API_KEY="sk-ant-..."

# Required for GPT models (gpt55, gpt4o, o1-preview, o1-mini)
export OPENAI_API_KEY="sk-..."
```

### Model Configuration

Models are defined in `config.json`. Default models include:

| Key | Model | Provider | Cost (input/output per 1K tokens) |
|-----|-------|----------|-----------------------------------|
| opus55 | Claude Opus 5.5 | Anthropic | $0.004 / $0.020 |
| sonnet55 | Claude Sonnet 5.5 | Anthropic | $0.002 / $0.010 |
| haiku55 | Claude Haiku 5.5 | Anthropic | $0.0001 / $0.0005 (prompts up to 100k tokens; 5x above) |
| opus47 | Claude Opus 4.7 | Anthropic | $0.005 / $0.025 |
| opus46 | Claude Opus 4.6 | Anthropic | $0.005 / $0.025 |
| opus45 | Claude Opus 4.5 | Anthropic | $0.015 / $0.075 |
| opus | Claude Opus 3 | Anthropic | $0.015 / $0.075 |
| sonnet | Claude Sonnet 3.5 | Anthropic | $0.003 / $0.015 |
| haiku | Claude Haiku 3 | Anthropic | $0.00025 / $0.00125 |
| gpt4o | GPT-4o | OpenAI | $0.005 / $0.015 |
| gpt55 | GPT-5.5 (Responses API) | OpenAI | $0.005 / $0.030 |
| cli | Manual Input | Local | Free |

## Usage

### Basic Conversation

Run two Claude Opus models in conversation:

```bash
python backrooms.py --lm opus opus --template galleries/love_gallery
```

Run Claude Opus 4.7 instances with turn limit:

```bash
python backrooms.py --lm opus47 opus47 --template scenarios/cosmic_dialogue --max-turns 20
```

Run Claude Sonnet 5.5 or Haiku 5.5 (adaptive thinking; override `effort` in `config.json` metadata):

```bash
python backrooms.py --lm sonnet55 sonnet55 --template galleries/flux_gallery --max-turns 12
python backrooms.py --lm haiku55 haiku55 --template introspective/self_os --max-turns 8
```

Run GPT-5.5 (OpenAI Responses API; configure `reasoning_effort` under `metadata` in `config.json` if needed):

```bash
python backrooms.py --lm gpt55 gpt55 --template galleries/love_gallery --max-turns 10
```

### CLI Options

```
python backrooms.py [OPTIONS]

Model Selection:
  --lm MODEL [MODEL ...]   Models to use (default: opus opus)
  --template, -t NAME      Conversation template
  --lang {en,es}           Template language (default: en)

Aesthetics:
  --seed N                 Reproducible palette/glyph/composition draw
  --palette NAME           Lock a named palette
  --charset NAME           Lock a named glyph family
  --composition NAME       Lock a named composition

Session:
  --max-turns N            Maximum turns (default: unlimited)
  --config, -c FILE        Configuration file (default: config.json)
  --mode {standard,introspective}  Conversation mode

Interactive:
  --interactive, -i        Enable pause/intervene/stats commands
  --step                   Start in step-by-step mode

Rendering:
  --no-rich                Disable Rich UI, use plain text

Batch Mode:
  --batch, -b FILE         Batch configuration file (YAML/JSON)
  --use-batch-api          Force Anthropic Batch API (50% discount)
  --background, -bg        Run batch in background
  --pid-file FILE          Write PID to file (requires --background)

Output:
  --output-dir, -o DIR     Custom output directory
  --verbose, -v            Verbose output
  --quiet, -q              Minimal output

Utilities:
  --list-models            List available models
  --list-templates         List available templates
  --list-aesthetics        List palettes, glyph families, compositions
  --dry-run                Validate configuration without running
```

### Interactive Mode

Start with `--interactive` to enable runtime controls:

```bash
python backrooms.py --lm opus opus --template galleries/love_gallery --interactive
```

Commands:
- `p`, `pause` - Pause conversation
- `c`, `continue` - Resume conversation
- `n`, `next`, `step` - Advance one turn (step mode)
- `i <message>` - Inject intervention
- `s`, `stats` - Show statistics
- `q`, `quit` - Stop conversation
- `h`, `help` - Show help

### Batch Mode

Execute multiple conversations from a configuration file.

**batch_config.yaml:**

```yaml
batch_config:
  parallel_limit: 2
  description: "Gallery exploration"
  output_directory: "BackroomsLogs/batch"

conversations:
  - id: opus45_gallery
    models: [opus45, opus45]
    template: galleries/love_gallery
    max_turns: 20
    language: en

  - id: sonnet_scenario
    models: [sonnet, sonnet]
    template: scenarios/cosmic_dialogue
    max_turns: 15
    language: en
```

**Run batch:**

```bash
# Standard parallel execution
python backrooms.py --batch batch_config.yaml

# Anthropic Batch API (50% discount, async processing)
python backrooms.py --batch batch_config.yaml --use-batch-api

# Background execution
python backrooms.py --batch batch_config.yaml --background --pid-file batch.pid
```

### Anthropic Batch API

For Anthropic-only batches, use `--use-batch-api` for 50% cost reduction:

- Async processing (may take several minutes)
- All models must be Anthropic (opus, opus45, sonnet, haiku)
- Results saved to output directory when complete

## Templates

Templates define conversation prompts and roles. Located in `templates/`:

```
templates/
  galleries/       # ANSI art galleries
  scenarios/       # Dialogue scenarios
  dialogues/       # Structured discussions
  creative/        # Creative writing
  cli/             # World interface prompts
  introspective/   # Self-reflection mode
```

List available templates:

```bash
python backrooms.py --list-templates
```

## Logs

Logs are saved to `BackroomsLogs/` in structured format:

```
BackroomsLogs/
  2025/
    01/
      21/
        love_gallery/
          opus_opus_love_gallery_20250121_143022.json
```

JSON logs include:
- Session metadata (models, template, duration)
- Complete conversation history
- Per-turn token counts and costs
- Events and errors

### Log Viewer

A static web explorer (`log-viewer/frontend/`) renders every session in `BackroomsLogs/` as a terminal transcript:

```bash
cd log-viewer/frontend
npm install
npm run dev
```

See `log-viewer/README.md` for deployment details.

## Project Structure

```
universal-backrooms/
  backrooms.py           # CLI entry point
  config.json            # Model configurations
  
  backrooms/             # Core engine
    core/                # Data models, configuration
    orchestration/       # Session, batch execution
    providers/           # API integrations
    rendering/           # Terminal output
    templates/           # Template loading
  
  utils/                 # Logging, interactive session
  templates_src/         # Template sources (JSON), compiled to templates/ at startup
  templates/             # Compiled conversation templates (JSONL)
  examples/              # Sample batch configurations (run with --batch)
  scripts/               # One-off helper scripts
  docs/                  # Research notes
  BackroomsLogs/         # Recorded sessions (year/month/day/template/)
  log-viewer/            # Static web explorer for BackroomsLogs/
  backrooms-dashboard/   # Web dashboard to launch and monitor conversations
```

## Examples

**Two Claude Opus 4.5 models, limited turns:**

```bash
python backrooms.py --lm opus45 opus45 --template galleries/transcendent_gallery --max-turns 30
```

**Dry run validation:**

```bash
python backrooms.py --lm opus45 opus45 --template galleries/love_gallery --dry-run
```

**Batch with verbose output:**

```bash
python backrooms.py --batch experiments.yaml --use-batch-api --verbose
```

**Background batch with PID tracking:**

```bash
python backrooms.py --batch experiments.yaml --background --pid-file run.pid
tail -f batch_background_*.log  # Monitor progress
```

## License

MIT

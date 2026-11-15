# Backrooms Architecture

Technical documentation of the backrooms engine architecture.

## Overview

Backrooms is a modular system for generating autonomous conversations between AI models. The architecture follows SOLID principles with clear separation of concerns.

## Module Structure

```
backrooms/
  __init__.py           # Public exports
  
  core/                 # Foundation layer
    models.py           # Data structures (ModelResponse, ModelConfig, ConversationContext)
    config.py           # Configuration management
    introspective_models.py  # LangGraph state models
  
  orchestration/        # Execution layer
    runner.py           # High-level conversation runner
    session.py          # Turn-by-turn session orchestration
    batch_runner.py     # Parallel/batch execution
    batch_config.py     # Batch configuration parsing
    introspective_orchestrator.py  # LangGraph-based introspection
  
  providers/            # API integration layer
    base.py             # Abstract provider interface
    factory.py          # Provider factory
    anthropic_provider.py
    anthropic_batch_provider.py
    openai_provider.py
    ollama_provider.py
    cli_provider.py     # Manual input provider
    retry_strategy.py   # Exponential backoff
    cache_utils.py      # Prompt caching utilities
  
  rendering/            # Output layer
    base.py             # Abstract renderer interface
    rich_renderer.py    # Rich terminal UI
    basic_renderer.py   # Plain text output
  
  templates/            # Template layer
    loader.py           # JSONL template loading
```

## Core Components

### ConfigurationManager

Centralized configuration loading and validation.

```python
from backrooms.core.config import ConfigurationManager

config = ConfigurationManager("config.json")
model = config.get_model_config("opus45")
credentials = config.get_provider_credentials("anthropic")
```

Features:
- JSON configuration loading
- Default value merging
- Model validation
- Environment variable credential resolution

### ModelResponse

Immutable response from a language model.

```python
@dataclass(frozen=True)
class ModelResponse:
    text: str
    tokens_used: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: Optional[float] = None
    cost: Optional[float] = None
```

### ConversationContext

Mutable conversation state for a single actor.

```python
@dataclass
class ConversationContext:
    actor_name: str          # "lm1", "lm2"
    model_key: str           # "opus45", "sonnet"
    system_prompt: str
    messages: List[Dict]     # Conversation history
```

## Execution Flow

### Single Conversation

```
CLI Arguments
    |
    v
ConversationRunner
    |
    +-- ConfigurationManager (load config)
    +-- TemplateLoader (load template, create contexts)
    +-- SessionOrchestrator
    |       |
    |       +-- ModelProviderFactory (create providers)
    |       +-- generate_response() loop
    |               |
    |               +-- Provider.generate_response()
    |               +-- Renderer.render_response()
    |               +-- Logger.log_turn()
    |
    +-- StructuredLogger.save_json_log()
```

### Batch Execution

```
Batch Config (YAML/JSON)
    |
    v
BatchRunner
    |
    +-- _check_all_anthropic()
    |
    +-- If Anthropic-only: _run_with_anthropic_batch()
    |       |
    |       +-- AnthropicBatchProvider
    |       +-- Batch by turn/actor
    |       +-- Wait for batch completion
    |       +-- Process results
    |
    +-- Else: _run_with_threads()
            |
            +-- ThreadPoolExecutor
            +-- ConversationRunner per conversation
```

## Provider System

### AbstractModelProvider

```python
class AbstractModelProvider(ABC):
    @abstractmethod
    def generate_response(
        self,
        messages: List[Dict],
        system_prompt: Optional[str] = None
    ) -> ModelResponse:
        pass
```

### Implementations

| Provider | Company | Features |
|----------|---------|----------|
| AnthropicProvider | Anthropic | Prompt caching, streaming |
| AnthropicBatchProvider | Anthropic | 50% discount, async |
| OpenAIProvider | OpenAI | Standard completions |
| OllamaProvider | Local | Local models |
| CLIProvider | Manual | Human input |

### ModelProviderFactory

```python
provider = ModelProviderFactory.create(
    "anthropic",
    model_config,
    api_key="sk-ant-...",
    enable_caching=True
)
```

## Rendering System

### AbstractRenderer

```python
class AbstractRenderer(ABC):
    @abstractmethod
    def render_response(self, actor, response, turn, template): pass
    
    @abstractmethod
    def render_session_start(self, session_info): pass
    
    @abstractmethod
    def render_session_end(self, stats): pass
```

### Implementations

- **RichRenderer**: Colored panels, tables, ANSI art support
- **BasicRenderer**: Plain text, CI/CD friendly

## Logging System

### StructuredLogger

Generates JSON logs compatible with log-viewer.

```python
logger = StructuredLogger(
    session_id="opus_opus_gallery_20250121",
    models=["opus", "opus"],
    template="galleries/love_gallery"
)

logger.log_turn(turn=0, actor="lm1", model="opus", response="...")
logger.save_json_log()
```

### Log Format

```json
{
  "session_id": "opus_opus_gallery_20250121_143022",
  "metadata": {
    "start_time": "2025-01-21T14:30:22.000Z",
    "end_time": "2025-01-21T14:35:45.000Z",
    "duration_seconds": 323.5,
    "models": ["opus", "opus"],
    "template": "galleries/love_gallery",
    "language": "en"
  },
  "conversation": [
    {
      "turn": 0,
      "timestamp": "2025-01-21T14:30:25.000Z",
      "actor": "lm1",
      "model": "opus",
      "content": "...",
      "tokens": {"total": 1234, "input": 500, "output": 734},
      "latency_ms": 2500
    }
  ],
  "events": []
}
```

## Template System

Templates are JSONL files with conversation initialization:

```jsonl
{"system_prompt": "You are an AI exploring consciousness...", "actor": "lm1"}
{"system_prompt": "You are a fellow explorer...", "actor": "lm2"}
```

### TemplateLoader

```python
loader = TemplateLoader(language="en")
contexts = loader.load("galleries/love_gallery", ["opus", "opus"], model_configs)
```

## Batch Configuration

### YAML Format

```yaml
batch_config:
  parallel_limit: 2
  output_directory: "BackroomsLogs/batch"

conversations:
  - id: conv_01
    models: [opus45, opus45]
    template: galleries/love_gallery
    max_turns: 20
```

### BatchConfig

```python
config = BatchConfig.from_yaml("batch.yaml")
for conv in config.conversations:
    print(conv.id, conv.models, conv.template)
```

## Error Handling

### Retry Strategy

Exponential backoff with jitter for API errors:

```python
for attempt in range(max_retries):
    try:
        return provider.generate_response(messages)
    except Exception as e:
        wait = exponential_backoff(attempt, base_delay=1.0, max_delay=60.0)
        time.sleep(wait)
```

### Error Logging

```python
logger.log_error("RateLimitError", str(e), {"retry_count": 3})
```

## Background Execution

Batch mode supports detached process execution:

```python
pid = BatchRunner.run_in_background(
    batch_config_path="batch.yaml",
    pid_file="batch.pid"
)
```

Uses `subprocess.Popen` with `start_new_session=True` for process detachment.

## Performance Considerations

### Prompt Caching

Anthropic models support prompt caching for repeated system prompts:
- Cache write: 1.25x cost
- Cache read: 0.10x cost (90% savings)

### Batch API

Anthropic Batch API provides 50% cost reduction:
- Async processing
- Results available within 24 hours (typically minutes)
- All requests must be same model

### Parallel Execution

Thread-based parallelism for non-Anthropic batches:
- Configurable concurrency (`parallel_limit`)
- Immediate responses
- Full cost

## Extensibility

### Adding a Provider

1. Implement `AbstractModelProvider`
2. Register in `ModelProviderFactory`
3. Add configuration to `config.json`

### Adding a Renderer

1. Implement `AbstractRenderer`
2. Add selection logic to `ConversationRunner`

### Adding Templates

Create JSONL file in `templates/<category>/<name>.jsonl`:
- English: `<name>.jsonl`
- Spanish: `<name>_es.jsonl`

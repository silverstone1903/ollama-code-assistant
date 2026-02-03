# Ollama Code Assist

A comprehensive Python code assistance tool using local Ollama models. Includes MCP Server, FastAPI backend, and Streamlit UI.

## Features

- 🔧 **Code Completion** - Intelligent code completion based on context
- 📖 **Code Explanation** - Detailed explanations of code functionality
- 🔄 **Code Refactoring** - Improve code quality and readability
- 🐛 **Code Debugging** - Find and fix bugs with explanations
- 📝 **Documentation Generation** - Auto-generate docstrings and type hints
- 🧪 **Test Generation** - Create pytest unit tests automatically
- 👀 **Code Review** - Get feedback on code quality
- 🔀 **Language Conversion** - Convert code from other languages to Python

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Streamlit     │────▶│    FastAPI      │────▶│    Ollama       │
│   (Web UI)      │◀────│    (Backend)    │◀────│    (LLM)        │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                       │
        │               ┌───────┴───────┐
        │               │ Rate Limiter  │
        │               │ 10/min, 100/h │
        │               └───────────────┘
        │
┌───────┴───────┐
│   MCP Server  │◀──── VS Code / Cursor
└───────────────┘
```

## Requirements

- Python 3.11+
- Ollama installed and running
- A code-optimized model (recommended: `qwen2.5-coder:14b` or `deepseek-coder:6.7b`)

## Installation

1. **Clone and setup (using uv):**

   ```bash
   cd ollama-code-assist-mcp
   uv venv
   .venv\Scripts\activate  # Windows
   uv pip install -e ".[dev,web]"
   ```

2. **Pull a code model:**

   ```bash
   ollama pull qwen2.5-coder:14b
   # Or for lower VRAM:
   ollama pull deepseek-coder:6.7b
   ```

3. **Configure environment:**

   ```bash
   copy .env.example .env
   # Edit .env with your settings
   ```

## Usage

### Option 1: Streamlit Web UI (Recommended)

Start both FastAPI and Streamlit with one command:

```bash
# Windows
.\start_app.bat
# or
.\start_app.ps1
```

Or manually:

```bash
# Terminal 1: Start FastAPI
uv run python -m src.api

# Terminal 2: Start Streamlit
uv run streamlit run src/streamlit_app.py
```

Then open <http://localhost:8501> in your browser.

### Option 2: FastAPI Only

```bash
uv run python -m src.api
```

API docs available at <http://127.0.0.1:8000/docs>

### Option 3: MCP Server (VS Code / Cursor)

Add to your MCP settings (`settings.json` or `mcp.json`):

```json
{
  "mcpServers": {
    "ollama-code-assist": {
      "command": "uv",
      "args": ["run", "python", "-m", "src.server"],
      "cwd": "ollama-code-assist-mcp"
    }
  }
}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `complete_code` | Complete code at cursor position |
| `explain_code` | Explain what code does |
| `refactor_code` | Refactor for better quality |
| `debug_code` | Find and fix bugs |
| `document_code` | Generate documentation |
| `generate_tests` | Create unit tests |
| `review_code` | Code review feedback |
| `convert_to_python` | Convert from other languages |
| `list_models` | List available Ollama models |
| `set_model` | Change the active model |

## Configuration

Environment variables (`.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `qwen2.5-coder:14b` | Default model |
| `MODEL_TEMPERATURE` | `0.1` | Generation temperature |
| `MODEL_TOP_P` | `0.9` | Top-p sampling |
| `MODEL_MAX_TOKENS` | `4096` | Max output tokens |
| `MODEL_CONTEXT_LENGTH` | `8192` | Context window |

## Recommended Models for 16GB VRAM

| Model | Size | Quality | Speed |
|-------|------|---------|-------|
| `qwen2.5-coder:14b` | ~10GB | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| `deepseek-coder:6.7b` | ~5GB | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| `codellama:13b` | ~8GB | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| `deepseek-coder:33b-instruct-q4_K_M` | ~14GB | ⭐⭐⭐⭐⭐ | ⭐⭐ |

## Rate Limiting

The FastAPI backend includes rate limiting to prevent abuse:

| Limit | Value | Description |
|-------|-------|-------------|
| Per Minute | 10 requests | Maximum requests per minute |
| Per Hour | 100 requests | Maximum requests per hour |
| Cooldown | 60 seconds | Wait time when limit exceeded |

When rate limit is exceeded, the API returns HTTP 429 with remaining wait time.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API information |
| `/status` | GET | Server and model status |
| `/rate-limit` | GET | Current rate limit status |
| `/models` | GET | List available models |
| `/models/set` | POST | Set active model |
| `/complete` | POST | Code completion |
| `/explain` | POST | Code explanation |
| `/refactor` | POST | Code refactoring |
| `/debug` | POST | Code debugging |
| `/document` | POST | Generate documentation |
| `/tests` | POST | Generate tests |
| `/review` | POST | Code review |
| `/convert` | POST | Convert to Python |

## License

MIT

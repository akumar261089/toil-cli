# Getting Started (Simple - File Only)

A simplified guide to running AI OS without Docker, Redis, Vault, or PostgreSQL. Everything uses local files.

## Prerequisites

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.11+ | Runtime environment |
| Git | 2.30+ | Version control |

Optional but recommended:
- [Ollama](https://ollama.com) - For local LLM inference (no API keys needed)

## Quick Start (No Docker!)

### 1. Install Dependencies

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (macOS/Linux)
source .venv/bin/activate

# Install package with dev dependencies
pip install -e ".[dev]"
```

### 2. Configure Environment

```bash
# Copy the simple config (no external services needed!)
cp .env.local .env
```

The `.env.local` file is pre-configured for file-only operation:
- `APP_MODE=local` - Uses file-based storage
- `MEMORY_BACKEND=local` - JSON files instead of Redis
- `SECRETS_BACKEND=env` - Environment variables instead of Vault
- `DATABASE_URL=sqlite+aiosqlite:///./data/ai_os.db` - SQLite database

### 3. (Optional) Add AI API Keys

Edit `.env` to add at least one LLM provider:

```bash
# Option A: Anthropic (Claude)
ANTHROPIC_API_KEY=your-key-here

# Option B: OpenAI (GPT)
OPENAI_API_KEY=your-key-here

# Option C: Ollama (local, free)
# No key needed! Just install Ollama and run: ollama run llama3.2
```

### 4. Run the Server

```bash
# Start the API server
python -m uvicorn ai_os.api.main:app --reload --host 0.0.0.0 --port 8000
```

Or use the provided script:

```bash
# Windows
python run_local.py

# macOS/Linux
python3 run_local.py
```

### 5. Verify

```bash
# Health check
curl http://localhost:8000/health

# Interactive API docs
open http://localhost:8000/docs
```

---

## What's Different from Full Mode?

| Feature | Simple (This Guide) | Full (Docker) |
|---------|---------------------|---------------|
| **Database** | SQLite (file) | PostgreSQL |
| **Memory** | JSON files | Redis |
| **Secrets** | Environment vars | HashiCorp Vault |
| **Docker** | Not needed | Required |
| **Setup Time** | 2 minutes | 10+ minutes |

## File Storage Structure

All data is stored in `./data/`:

```
data/
├── ai_os.db              # SQLite database
├── memory/               # Working memory (JSON files)
│   └── default/
│       └── {session_id}/
│           └── {key}.json
├── sessions/             # Session storage
├── queue/                # Task queue
│   ├── pending/
│   ├── processing/
│   ├── completed/
│   └── dlq/              # Dead letter queue
└── secrets.json          # Secrets cache
```

## Configuration Options

### Using Ollama (Local LLM)

No API keys required:

```bash
# 1. Install Ollama (https://ollama.com)

# 2. Start Ollama
ollama serve

# 3. Pull a model (in another terminal)
ollama pull llama3.2

# 4. AI OS will automatically use Ollama
# The .env.local already has OLLAMA_HOST configured
```

### Using Cloud LLM Providers

Add to your `.env` file:

```bash
# Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-your-key

# OpenAI
OPENAI_API_KEY=sk-your-key
```

### Custom Data Directory

```bash
# Use a different location for file storage
DATA_DIR=/path/to/storage
```

## Running Tests

```bash
# Run all tests
pytest

# Run specific test types
pytest -m unit          # Unit tests only
pytest -m integration   # Integration tests (file-based)
pytest -m acceptance    # End-to-end tests
```

## Switching to Full Mode Later

If you want to upgrade to the full Docker-based setup later:

```bash
# 1. Stop the simple server (Ctrl+C)

# 2. Switch to full mode config
cp .env.example .env
# Edit .env and configure DATABASE_URL, REDIS_URL, VAULT_ADDR

# 3. Start Docker services
make docker-up

# 4. Run migrations
make migrate

# 5. Start server
make dev
```

See [GETTING_STARTED.md](GETTING_STARTED.md) for full setup details.

---

## Troubleshooting

### Import Errors

```bash
# Ensure you're in the virtual environment and package is installed
pip install -e ".[dev]"
```

### Port Already in Use

```bash
# Use a different port
python -m uvicorn ai_os.api.main:app --reload --port 8001
```

### Permission Errors (data directory)

```bash
# The app creates the data directory automatically
# If you get permission errors, create it manually:
mkdir -p data && chmod 755 data
```

### ModuleNotFoundError

```bash
# Make sure you installed in editable mode
pip install -e ".[dev]"

# Or run with python -m
python -m uvicorn ai_os.api.main:app --reload
```

---

## Next Steps

- Explore the API: http://localhost:8000/docs
- Read [GETTING_STARTED.md](GETTING_STARTED.md) for advanced features
- Review [README.md](README.md) for architecture overview

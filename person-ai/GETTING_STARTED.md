# Getting Started with AI OS

A comprehensive guide to setting up, running, and developing the Cognitive AI Operating System.

> **Quick Start Option**: Want to run without Docker/Redis/Vault/PostgreSQL?
> See **[GETTING_STARTED_SIMPLE.md](GETTING_STARTED_SIMPLE.md)** for file-only mode (SQLite + JSON files).

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Configuration](#configuration)
- [Development Workflow](#development-workflow)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Next Steps](#next-steps)

---

## Prerequisites

Before you begin, ensure you have the following installed:

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.11+ | Runtime environment |
| Docker | 20.10+ | Containerization |
| Docker Compose | 2.0+ | Multi-container orchestration |
| Make | 4.0+ | Build automation |
| Git | 2.30+ | Version control |

### System Requirements

- **OS**: Linux, macOS, or Windows with WSL2
- **RAM**: 4GB minimum (8GB recommended)
- **Disk**: 2GB free space
- **Network**: Internet access for Docker images and Python packages

### Verify Prerequisites

```bash
# Check Python version
python --version  # Should be 3.11 or higher

# Check Docker
docker --version
docker-compose --version

# Check Make
make --version
```

---

## Quick Start

Get the AI OS running in under 5 minutes:

### 1. Clone and Navigate

```bash
cd D:\2026-projects\person-ai
```

### 2. Install Dependencies

```bash
# Install with development dependencies
make dev-install
```

### 3. Start Infrastructure Services

```bash
# Start PostgreSQL, Redis, and Vault
make docker-up
```

### 4. Run Database Migrations

```bash
# Apply database schema
make migrate
```

### 5. Start Development Server

```bash
# Start the API server with auto-reload
make dev
```

The API will be available at `http://localhost:8000`

### 6. Verify Installation

```bash
# Health check
curl http://localhost:8000/health

# API documentation (interactive)
open http://localhost:8000/docs
```

---

## Installation

### Step 1: Environment Setup

Create a Python virtual environment (recommended):

```bash
# Create virtual environment
python -m venv .venv

# Activate on Windows
.venv\Scripts\activate

# Activate on macOS/Linux
source .venv/bin/activate
```

### Step 2: Install Dependencies

```bash
# Production dependencies only
make install

# Development dependencies (includes testing, linting, type-checking)
make dev-install
```

### Step 3: Configure Environment Variables

Create a `.env` file in the project root:

```bash
# Copy the example environment file
cp .env.example .env  # If available, or create manually
```

Edit `.env` with your configuration:

```env
# Application
APP_ENV=development
LOG_LEVEL=INFO
JWT_SECRET=your-secret-key-here

# Database (PostgreSQL)
DATABASE_URL=postgresql+asyncpg://postgres:devpassword@localhost:5432/ai_os

# Cache (Redis)
REDIS_URL=redis://localhost:6379/0

# Secrets (HashiCorp Vault)
VAULT_ADDR=http://localhost:8200
VAULT_TOKEN=dev-root-token

# AI Model API Keys (required for LLM features)
ANTHROPIC_API_KEY=your-anthropic-api-key
OPENAI_API_KEY=your-openai-api-key
```

### Step 4: Initialize Services

```bash
# Start Docker services (PostgreSQL, Redis, Vault)
make docker-up

# Wait for services to be healthy (about 30 seconds)
sleep 30

# Run database migrations
make migrate

# Setup Vault with development secrets (optional)
make setup-vault
```

---

## Configuration

### Database Configuration

The AI OS uses PostgreSQL 16 with asyncpg:

```yaml
# docker-compose.yml (default development settings)
PostgreSQL:
  Host: localhost:5432
  Database: ai_os
  User: postgres
  Password: devpassword
```

For production, use a strong password and enable SSL.

### Redis Configuration

Redis is used for caching and session storage:

```yaml
Redis:
  Host: localhost:6379
  Database: 0
  Persistence: AOF enabled
  Memory Limit: 256MB with LRU eviction
```

### Vault Configuration

HashiCorp Vault manages sensitive secrets:

```yaml
Vault:
  Address: http://localhost:8200
  Token: dev-root-token (development only!)
  Mode: Dev server (not for production)
```

**Important**: For production, use a properly configured Vault cluster with TLS and authentication.

### API Keys

The AI OS requires API keys for cloud LLM providers:

| Provider | Environment Variable | Get Key At |
|----------|---------------------|------------|
| Anthropic | `ANTHROPIC_API_KEY` | https://console.anthropic.com |
| OpenAI | `OPENAI_API_KEY` | https://platform.openai.com |

### Ollama (Local LLM)

AI OS supports local LLM inference via [Ollama](https://ollama.com):

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_DEFAULT_MODEL` | `llama3.2` | Default model name |

**Setup Ollama:**

1. Install Ollama:
   ```bash
   # macOS/Linux
   curl -fsSL https://ollama.com/install.sh | sh

   # Windows: Download from https://ollama.com/download
   ```

2. Start Ollama service:
   ```bash
   ollama serve
   ```

3. Pull a model:
   ```bash
   ollama pull llama3.2
   # Or other models: mistral, codellama, phi3, etc.
   ```

4. Verify Ollama is running:
   ```bash
   curl http://localhost:11434/api/tags
   ```

**Common Ollama Models:**

| Model | Size | Best For |
|-------|------|----------|
| `llama3.2` | 3B | Fast, efficient general tasks |
| `llama3.2:70b` | 70B | Complex reasoning |
| `mistral` | 7B | Balanced performance |
| `codellama` | 7B-70B | Code generation |
| `phi3` | 3.8B | Lightweight tasks |

**Configuration Example:**

```env
# Use Ollama as primary provider
ANTHROPIC_API_KEY=your-anthropic-key
OPENAI_API_KEY=your-openai-key
OLLAMA_HOST=http://localhost:11434
OLLAMA_DEFAULT_MODEL=llama3.2
```

**Note**: Ollama runs locally and requires no API key. The router will automatically fall back to cloud providers if Ollama is unavailable.

---

## Development Workflow

### Project Structure

```
ai-os/
├── ai_os/                  # Main source code
│   ├── api/                # FastAPI application
│   │   ├── gateway.py      # API gateway with sessions
│   │   ├── main.py         # Phase 2 main app
│   │   └── routes/         # API route handlers
│   ├── cognitive/          # Cognitive brain components
│   │   ├── identity_engine.py
│   │   ├── principles_engine.py
│   │   ├── reasoning_engine.py
│   │   └── strategies/     # Reasoning strategies
│   ├── core/               # Core utilities
│   ├── memory/             # Memory system
│   ├── models/             # Model router
│   ├── planning/           # Planning system
│   ├── safety/             # Safety components
│   ├── secrets/            # Secrets management
│   ├── tools/              # Tool executor
│   └── observability/        # Logging and metrics
├── alembic/                # Database migrations
├── prompts/                # YAML prompt files
├── tests/                  # Test suite
│   ├── unit/               # Unit tests
│   ├── integration/        # Integration tests
│   └── acceptance/           # End-to-end tests
├── pyproject.toml          # Project configuration
├── docker-compose.yml      # Docker services
└── Makefile                # Build automation
```

### Available Make Commands

```bash
# Installation
make install              # Install production dependencies
make dev-install          # Install with dev dependencies

# Development
make dev                  # Start development server
make docker-up            # Start Docker services
make docker-down          # Stop Docker services
make docker-logs          # View service logs
make shell                # Open shell in app container

# Database
make migrate              # Run database migrations
make migrate-create       # Create new migration

# Testing
make test                 # Run all tests
make test-unit            # Run unit tests only
make test-integration     # Run integration tests
make test-acceptance      # Run acceptance tests
make test-load            # Run load tests

# Code Quality
make lint                 # Run ruff linter
make format               # Format code with ruff
make type-check           # Run mypy type checker

# Cleanup
make clean                # Remove build artifacts
```

### Development Server

Start the development server with auto-reload:

```bash
make dev
```

This command:
1. Starts Docker services (if not running)
2. Applies database migrations
3. Starts the API server on port 8000

### Manual Server Start

For more control, start components manually:

```bash
# 1. Start infrastructure
docker-compose up -d postgres redis vault

# 2. Apply migrations
alembic upgrade head

# 3. Start server
uvicorn ai_os.api.main:app --reload --host 0.0.0.0 --port 8000
```

### Code Quality

Before committing, ensure code quality:

```bash
# Format code
make format

# Run linter
make lint

# Type checking
make type-check

# Run tests
make test
```

### Creating Database Migrations

When modifying database models:

```bash
# Create a new migration
make migrate-create
# Enter migration message when prompted

# Apply the migration
make migrate
```

---

## Testing

The AI OS has a comprehensive test suite organized by type:

### Test Structure

```
tests/
├── conftest.py             # Pytest configuration and fixtures
├── unit/                   # Fast, isolated unit tests
│   ├── test_*.py
│   ├── cognitive/
│   └── planning/
├── integration/            # Component integration tests
└── acceptance/             # End-to-end scenarios
```

### Running Tests

```bash
# All tests with coverage
make test

# Specific test types
make test-unit            # Unit tests only
make test-integration     # Integration tests only
make test-acceptance      # Acceptance tests only

# With detailed output
pytest -v --tb=short

# Specific test file
pytest tests/unit/test_circuit_breaker.py -v

# With coverage report
pytest --cov=ai_os --cov-report=html
```

### Test Configuration

Tests are configured in `pyproject.toml`:

- **Coverage target**: 80% minimum
- **Timeout**: 60 seconds per test
- **Markers**: unit, integration, acceptance, slow, load

### Writing Tests

Example unit test:

```python
import pytest
from ai_os.safety.circuit_breaker import CircuitBreaker

@pytest.mark.unit
async def test_circuit_breaker_opens_on_failure():
    cb = CircuitBreaker(failure_threshold=3)

    # Simulate failures
    for _ in range(3):
        with pytest.raises(Exception):
            async with cb:
                raise Exception("fail")

    assert cb.state == "open"
```

---

## Troubleshooting

### Common Issues

#### Issue: `ModuleNotFoundError: No module named 'ai_os'`

**Cause**: Package not installed in editable mode

**Solution**:
```bash
pip install -e ".[dev]"
```

#### Issue: Database connection errors

**Cause**: PostgreSQL not running or misconfigured

**Solution**:
```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View logs
docker-compose logs postgres

# Restart
docker-compose restart postgres

# Wait and retry
sleep 5
make migrate
```

#### Issue: `alembic: command not found`

**Cause**: Dependencies not installed or PATH issue

**Solution**:
```bash
# Install dependencies
pip install -e ".[dev]"

# Or use Python module
python -m alembic upgrade head
```

#### Issue: Redis connection refused

**Cause**: Redis not started

**Solution**:
```bash
# Start Redis
docker-compose up -d redis

# Verify
redis-cli ping  # Should return PONG
```

#### Issue: Port already in use

**Cause**: Another service using port 8000, 5432, 6379, or 8200

**Solution**:
```bash
# Find process using port
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Stop the process or change ports in docker-compose.yml
```

#### Issue: Test failures with coverage < 80%

**Cause**: Not enough code covered by tests

**Solution**:
```bash
# View coverage report
open htmlcov/index.html

# Run specific tests
pytest tests/unit/ -v
```

### Docker Issues

#### Issue: `docker-compose` command not found

**Solution** (Docker Desktop 3.2+):
```bash
# Use newer command
docker compose up -d
```

#### Issue: Permission denied on Docker

**Solution**:
```bash
# Add user to docker group (Linux)
sudo usermod -aG docker $USER
# Log out and back in
```

#### Issue: Container won't start

**Solution**:
```bash
# Clean restart
docker-compose down -v
docker-compose up -d

# Rebuild
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Environment Issues

#### Issue: Environment variables not loading

**Solution**:
```bash
# Ensure .env is loaded
export $(cat .env | xargs)

# Or use python-dotenv
python -c "from dotenv import load_dotenv; load_dotenv()"
```

### API Issues

#### Issue: 503 Service Unavailable

**Cause**: Model router or other component not initialized

**Solution**:
- Check logs: `make docker-logs`
- Verify all services are healthy: `docker-compose ps`
- Restart: `make docker-down && make docker-up`

#### Issue: Authentication errors

**Cause**: Missing or invalid JWT_SECRET

**Solution**:
```bash
# Set JWT secret
export JWT_SECRET=$(openssl rand -hex 32)

# Or add to .env
echo "JWT_SECRET=$(openssl rand -hex 32)" >> .env
```

### Performance Issues

#### Issue: Slow test execution

**Solution**:
```bash
# Run tests in parallel
pytest -n auto

# Skip slow tests
pytest -m "not slow"
```

### Getting Help

If issues persist:

1. Check logs: `make docker-logs`
2. Review [README.md](README.md) for architecture details
3. Check phase documentation: `phase1.md`, `phase2.md`, etc.
4. Run diagnostics:
   ```bash
   curl http://localhost:8000/health
   curl http://localhost:8000/metrics
   ```

---

## Next Steps

### Explore the API

Once running, explore the API:

```bash
# Interactive documentation
open http://localhost:8000/docs

# Alternative documentation
open http://localhost:8000/redoc

# Health check
curl http://localhost:8000/health

# System status (Phase 2+)
curl http://localhost:8000/api/v1/system/status
```

### Learn the Architecture

Read the phase documentation:

| Phase | File | Description |
|-------|------|-------------|
| 1 | [phase1.md](phase1.md) | Foundation Core |
| 2 | [phase2.md](phase2.md) | Cognitive Brain |
| 3 | [phase3.md](phase3.md) | Agent Ecosystem |
| 4 | [phase4.md](phase4.md) | Distributed Operation |
| 5 | [phase5.md](phase5.md) | User Interaction Layer |
| 6 | [phase6.md](phase6.md) | Self-Improvement |

### Development Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com
- **SQLAlchemy**: https://docs.sqlalchemy.org
- **Alembic**: https://alembic.sqlalchemy.org
- **Pydantic**: https://docs.pydantic.dev

### Contributing

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Make changes following code quality standards
3. Run tests: `make test`
4. Run linters: `make lint format type-check`
5. Commit with clear messages
6. Push and create a pull request

### Production Deployment

For production deployment:

1. Use production-grade PostgreSQL, Redis, and Vault
2. Enable TLS/SSL for all connections
3. Use strong secrets (not dev defaults)
4. Configure proper logging and monitoring
5. Set up backup and disaster recovery
6. Review security best practices in phase documentation

---

## Quick Reference

### Common Commands

```bash
# Full development cycle
make dev-install && make docker-up && make migrate && make dev

# Testing cycle
make test && make lint && make type-check

# Cleanup
make clean && make docker-down

# Database
make migrate-create  # Create migration
make migrate         # Apply migrations

# Logs
make docker-logs     # All services
docker-compose logs -f app    # Just the app
```

### Key URLs

| Service | URL | Description |
|---------|-----|-------------|
| API | http://localhost:8000 | Main API endpoint |
| Docs | http://localhost:8000/docs | Interactive API documentation |
| Metrics | http://localhost:8000/metrics | Prometheus metrics |
| Health | http://localhost:8000/health | Health check endpoint |
| Vault UI | http://localhost:8200 | Vault web interface |

### Environment Variables

| Variable | Default | Required |
|----------|---------|----------|
| `DATABASE_URL` | See docker-compose.yml | Yes |
| `REDIS_URL` | redis://localhost:6379/0 | Yes |
| `VAULT_ADDR` | http://localhost:8200 | Yes |
| `VAULT_TOKEN` | dev-root-token | Dev only |
| `JWT_SECRET` | - | Yes |
| `ANTHROPIC_API_KEY` | - | For LLM |
| `OPENAI_API_KEY` | - | For LLM |
| `APP_ENV` | development | Yes |
| `LOG_LEVEL` | INFO | No |

---

## Support

For issues, questions, or contributions:

1. Review existing documentation
2. Check the troubleshooting section above
3. Review logs and error messages
4. Consult phase-specific documentation

---

**Happy building with AI OS!**

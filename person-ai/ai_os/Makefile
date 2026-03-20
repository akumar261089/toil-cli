.PHONY: help install dev-install test test-unit test-integration test-acceptance lint format type-check clean docker-up docker-down docker-logs migrate migrate-create shell

# Default target
help:
	@echo "AI OS - Phase 1: Foundation Core"
	@echo ""
	@echo "Available commands:"
	@echo "  make install          Install production dependencies"
	@echo "  make dev-install      Install development dependencies"
	@echo "  make test             Run all tests"
	@echo "  make test-unit        Run unit tests only"
	@echo "  make test-integration Run integration tests (requires services)"
	@echo "  make test-acceptance  Run acceptance tests (end-to-end)"
	@echo "  make lint             Run linting (ruff)"
	@echo "  make format           Format code (ruff)"
	@echo "  make type-check       Run type checking (mypy)"
	@echo "  make clean            Clean build artifacts"
	@echo "  make docker-up        Start Docker services"
	@echo "  make docker-down      Stop Docker services"
	@echo "  make docker-logs      View Docker logs"
	@echo "  make migrate          Run database migrations"
	@echo "  make migrate-create   Create new migration"
	@echo "  make shell            Open Python shell with app context"
	@echo "  make run              Run development server"
	@echo "  make run-prod         Run production server"

# Installation
install:
	pip install -e .

dev-install:
	pip install -e ".[dev]"
	pre-commit install

# Testing
test:
	pytest -v

test-unit:
	pytest -v -m unit

test-integration:
	pytest -v -m integration

test-acceptance:
	pytest -v -m acceptance

test-coverage:
	pytest --cov=ai_os --cov-report=html --cov-report=term

# Code quality
lint:
	ruff check .
	ruff check --select I .

format:
	ruff format .
	ruff check --select I --fix .

type-check:
	mypy ai_os

# Cleanup
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Docker
docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-build:
	docker-compose build

# Database migrations
migrate:
	alembic upgrade head

migrate-create:
	@read -p "Migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

migrate-down:
	alembic downgrade -1

migrate-history:
	alembic history

# Development
shell:
	python -c "from ai_os.api.main import app; import asyncio; from ai_os.core.context import RequestContext, set_current_context; ctx = RequestContext(user_id='dev', session_id='dev', correlation_id='dev', request_id='dev'); set_current_context(ctx); print('Shell ready with app context')" -i

run:
	uvicorn ai_os.api.main:app --host 0.0.0.0 --port 8000 --reload

run-prod:
	uvicorn ai_os.api.main:app --host 0.0.0.0 --port 8000 --workers 4

# Setup vault secrets (development)
setup-vault:
	@echo "Setting up Vault for development..."
	@sleep 2
	@curl -s -X POST http://localhost:8200/v1/sys/mounts/secret \
		-H "X-Vault-Token: dev-root-token" \
		-d '{"type": "kv", "options": {"version": "2"}}' || true
	@curl -s -X POST http://localhost:8200/v1/secret/data/dev/anthropic \
		-H "X-Vault-Token: dev-root-token" \
		-d '{"data": {"api_key": "dev-anthropic-key"}}' || true
	@curl -s -X POST http://localhost:8200/v1/secret/data/dev/openai \
		-H "X-Vault-Token: dev-root-token" \
		-d '{"data": {"api_key": "dev-openai-key"}}' || true
	@curl -s -X POST http://localhost:8200/v1/secret/data/dev/jwt \
		-H "X-Vault-Token: dev-root-token" \
		-d '{"data": {"secret_key": "dev-jwt-secret"}}' || true
	@echo "Vault setup complete!"

# CI pipeline
ci: lint type-check test
	@echo "CI pipeline complete!"

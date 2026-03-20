.PHONY: help install dev-install test test-unit test-integration test-acceptance test-load lint format type-check clean docker-up docker-down docker-logs migrate migrate-create shell

help:
	@echo "AI OS - Phase 1 Foundation Core"
	@echo ""
	@echo "Available commands:"
	@echo "  make install          Install production dependencies"
	@echo "  make dev-install      Install with dev dependencies"
	@echo "  make test             Run all tests"
	@echo "  make test-unit        Run unit tests only"
	@echo "  make test-integration Run integration tests only"
	@echo "  make test-acceptance  Run acceptance tests only"
	@echo "  make test-load        Run load tests"
	@echo "  make lint             Run ruff linter"
	@echo "  make format           Format code with ruff"
	@echo "  make type-check       Run mypy type checker"
	@echo "  make clean            Clean build artifacts"
	@echo "  make docker-up        Start Docker Compose services"
	@echo "  make docker-down      Stop Docker Compose services"
	@echo "  make docker-logs      View Docker Compose logs"
	@echo "  make migrate          Run database migrations"
	@echo "  make migrate-create   Create new migration"
	@echo "  make shell            Open shell in app container"
	@echo "  make dev              Start development server"
	@echo "  make setup-vault      Setup Vault with dev secrets"

install:
	pip install -e .

dev-install:
	pip install -e ".[dev]"
	pre-commit install

test:
	pytest -v --tb=short

test-unit:
	pytest -v -m unit --tb=short

test-integration:
	pytest -v -m integration --tb=short

test-acceptance:
	pytest -v -m acceptance --tb=short

test-load:
	pytest -v -m load --tb=short

lint:
	ruff check ai_os tests

format:
	ruff format ai_os tests

type-check:
	mypy ai_os

clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache htmlcov
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

migrate:
	alembic upgrade head

migrate-create:
	@read -p "Migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

shell:
	docker-compose exec app bash

dev: docker-up
	@echo "Waiting for services to be healthy..."
	@sleep 5
	alembic upgrade head
	python -m ai_os.scripts.setup_vault || true
	uvicorn ai_os.api.main:app --host 0.0.0.0 --port 8000 --reload

setup-vault:
	python -m ai_os.scripts.setup_vault

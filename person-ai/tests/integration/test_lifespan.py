"""Integration tests for API lifespan module.

Tests the startup validation and shutdown cleanup functionality.
"""

import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi import FastAPI

from ai_os.config import settings, MemoryBackend, SecretsBackend
from ai_os.api.lifespan import (
    validate_backends,
    log_startup_summary,
    shutdown_backends,
    startup_validation,
    lifespan,
)
from ai_os.memory.router import reset_memory_clients
from ai_os.secrets.router import reset_secrets_client


@pytest_asyncio.fixture(autouse=True)
async def reset_all():
    """Reset all clients before each test."""
    reset_memory_clients()
    reset_secrets_client()
    yield
    await shutdown_backends()
    reset_memory_clients()
    reset_secrets_client()


@pytest_asyncio.fixture
async def local_dev_settings():
    """Create settings for local development mode."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Store original values
        original_memory_backend = settings.memory_backend
        original_secrets_backend = settings.secrets_backend
        original_data_dir = settings.data_dir

        # Set local mode
        settings.memory_backend = MemoryBackend.LOCAL
        settings.secrets_backend = SecretsBackend.ENV
        settings.data_dir = Path(tmpdir)

        reset_memory_clients()
        reset_secrets_client()

        yield settings

        # Restore original values
        settings.memory_backend = original_memory_backend
        settings.secrets_backend = original_secrets_backend
        settings.data_dir = original_data_dir
        reset_memory_clients()
        reset_secrets_client()


class TestValidateBackends:
    """Tests for backend validation."""

    async def test_validate_local_backends(self, local_dev_settings):
        """Test validating backends in local mode."""
        results = await validate_backends()

        assert "configuration" in results
        assert "memory" in results
        assert "secrets" in results

        # Memory should be ready (file-based)
        assert results["memory"]["tier1"]["status"] == "ready"
        assert results["memory"]["tier2"]["status"] == "ready"

        # Secrets should be ready (env-based)
        assert results["secrets"]["status"] == "ready"

    async def test_validate_creates_directories(self, local_dev_settings):
        """Test that validation creates data directories."""
        await validate_backends()

        assert settings.data_dir.exists()
        assert settings.memory_dir.exists()
        assert settings.sessions_dir.exists()
        assert settings.queue_dir.exists()


class TestStartupSummary:
    """Tests for startup summary logging."""

    async def test_log_startup_summary(self, local_dev_settings, caplog):
        """Test that startup summary is logged."""
        import structlog

        # Configure structlog to capture logs
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

        validation_results = await validate_backends()
        log_startup_summary(validation_results)

        # Summary should be logged (we can't easily capture structlog output,
        # but we can verify no exception is raised)


class TestShutdownBackends:
    """Tests for backend shutdown."""

    async def test_shutdown_local_backends(self, local_dev_settings):
        """Test shutting down local backends."""
        # First initialize
        await validate_backends()

        # Then shutdown
        await shutdown_backends()

        # Should complete without error


class TestStartupValidation:
    """Tests for startup_validation convenience function."""

    async def test_startup_validation_local(self, local_dev_settings):
        """Test startup validation in local mode."""
        results = await startup_validation()

        assert "configuration" in results
        assert "memory" in results
        assert "secrets" in results

        # All backends should be ready
        assert results["memory"]["tier1"]["status"] == "ready"
        assert results["memory"]["tier2"]["status"] == "ready"
        assert results["secrets"]["status"] == "ready"


class TestLifespan:
    """Tests for the lifespan context manager."""

    async def test_lifespan_context_manager(self, local_dev_settings):
        """Test the lifespan context manager."""
        app = FastAPI()

        async with lifespan(app):
            # Should be initialized
            pass

        # Should be shut down after exiting context

    async def test_lifespan_handles_errors(self, local_dev_settings):
        """Test that lifespan handles startup errors."""
        app = FastAPI()

        # Temporarily set invalid configuration
        original_backend = settings.memory_backend
        settings.memory_backend = MemoryBackend.REDIS
        settings.redis_url = None
        reset_memory_clients()

        try:
            with pytest.raises(RuntimeError) as exc_info:
                async with lifespan(app):
                    pass

            assert "Failed to start AI OS" in str(exc_info.value)
        finally:
            settings.memory_backend = original_backend
            reset_memory_clients()


class TestConfigurationIntegration:
    """Integration tests for full configuration scenarios."""

    async def test_local_development_mode(self, local_dev_settings):
        """Test full local development mode setup."""
        results = await validate_backends()

        # Verify configuration
        config = results["configuration"]
        assert config["memory_backend"] == "local"
        assert config["secrets_backend"] == "env"

        # Verify all backends are ready
        assert results["memory"]["tier1"]["status"] == "ready"
        assert results["memory"]["tier2"]["status"] == "ready"
        assert results["secrets"]["status"] == "ready"

        # Verify directories exist
        assert settings.memory_dir.exists()
        assert (settings.memory_dir / "tier2").exists()  # Tier 2 subdirectory

    async def test_backend_summary_in_results(self, local_dev_settings):
        """Test that backend summary is included in results."""
        results = await validate_backends()

        config = results["configuration"]
        assert "app_mode" in config
        assert "memory_backend" in config
        assert "secrets_backend" in config
        assert "data_dir" in config
        assert "database_url" in config

"""Tests for configuration system.

Tests the settings module and backend configuration validation.
"""

import os
import tempfile
from pathlib import Path

import pytest
from pydantic import ValidationError

from ai_os.config import settings, MemoryBackend, SecretsBackend, AppEnvironment
from ai_os.config.backends import MemoryBackend as BackendsMemory, SecretsBackend as BackendsSecrets
from ai_os.config.settings import Settings


class TestMemoryBackend:
    """Tests for MemoryBackend enum."""

    def test_memory_backend_values(self):
        """Test that MemoryBackend has correct values."""
        assert MemoryBackend.REDIS == "redis"
        assert MemoryBackend.LOCAL == "local"

    def test_memory_backend_from_string(self):
        """Test creating MemoryBackend from string."""
        assert MemoryBackend("redis") == MemoryBackend.REDIS
        assert MemoryBackend("local") == MemoryBackend.LOCAL


class TestSecretsBackend:
    """Tests for SecretsBackend enum."""

    def test_secrets_backend_values(self):
        """Test that SecretsBackend has correct values."""
        assert SecretsBackend.VAULT == "vault"
        assert SecretsBackend.ENV == "env"

    def test_secrets_backend_from_string(self):
        """Test creating SecretsBackend from string."""
        assert SecretsBackend("vault") == SecretsBackend.VAULT
        assert SecretsBackend("env") == SecretsBackend.ENV


class TestSettingsDefaults:
    """Tests for Settings default values."""

    def test_default_memory_backend(self):
        """Test default memory backend is LOCAL."""
        assert settings.memory_backend == MemoryBackend.LOCAL

    def test_default_secrets_backend(self):
        """Test default secrets backend is ENV."""
        assert settings.secrets_backend == SecretsBackend.ENV

    def test_default_data_dir(self):
        """Test default data directory."""
        assert settings.data_dir == Path("./data")

    def test_default_log_level(self):
        """Test default log level."""
        assert settings.log_level == "INFO"

    def test_default_memory_ttl(self):
        """Test default memory TTL."""
        assert settings.memory_default_ttl == 3600

    def test_default_memory_max_size(self):
        """Test default memory max size."""
        assert settings.memory_max_size == 2 * 1024 * 1024


class TestSettingsValidation:
    """Tests for Settings validation."""

    def test_local_mode_no_redis_required(self):
        """Test that local mode doesn't require Redis URL."""
        # Should not raise
        Settings(memory_backend=MemoryBackend.LOCAL)

    def test_redis_mode_requires_redis_url(self):
        """Test that Redis mode requires REDIS_URL."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(
                memory_backend=MemoryBackend.REDIS,
                redis_url=None
            )
        assert "REDIS_URL is required" in str(exc_info.value)

    def test_redis_mode_with_redis_url(self):
        """Test that Redis mode works with REDIS_URL."""
        # Should not raise
        Settings(
            memory_backend=MemoryBackend.REDIS,
            redis_url="redis://localhost:6379"
        )

    def test_env_mode_no_vault_required(self):
        """Test that env mode doesn't require Vault config."""
        # Should not raise
        Settings(secrets_backend=SecretsBackend.ENV)

    def test_vault_mode_requires_vault_addr(self):
        """Test that Vault mode requires VAULT_ADDR."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(
                secrets_backend=SecretsBackend.VAULT,
                vault_addr=None,
                vault_token="token"
            )
        assert "VAULT_ADDR is required" in str(exc_info.value)

    def test_vault_mode_requires_vault_token(self):
        """Test that Vault mode requires VAULT_TOKEN."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(
                secrets_backend=SecretsBackend.VAULT,
                vault_addr="http://localhost:8200",
                vault_token=None
            )
        assert "VAULT_TOKEN is required" in str(exc_info.value)

    def test_vault_mode_with_all_config(self):
        """Test that Vault mode works with full config."""
        # Should not raise
        Settings(
            secrets_backend=SecretsBackend.VAULT,
            vault_addr="http://localhost:8200",
            vault_token="test-token"
        )

    def test_memory_backend_string_validation(self):
        """Test memory backend string validation."""
        # Valid values
        assert Settings(memory_backend="redis").memory_backend == MemoryBackend.REDIS
        assert Settings(memory_backend="local").memory_backend == MemoryBackend.LOCAL
        assert Settings(memory_backend="REDIS").memory_backend == MemoryBackend.REDIS
        assert Settings(memory_backend="LOCAL").memory_backend == MemoryBackend.LOCAL

        # Invalid value
        with pytest.raises(ValidationError):
            Settings(memory_backend="invalid")

    def test_secrets_backend_string_validation(self):
        """Test secrets backend string validation."""
        # Valid values
        assert Settings(secrets_backend="vault").secrets_backend == SecretsBackend.VAULT
        assert Settings(secrets_backend="env").secrets_backend == SecretsBackend.ENV
        assert Settings(secrets_backend="VAULT").secrets_backend == SecretsBackend.VAULT
        assert Settings(secrets_backend="ENV").secrets_backend == SecretsBackend.ENV

        # Invalid value
        with pytest.raises(ValidationError):
            Settings(secrets_backend="invalid")


class TestSettingsProperties:
    """Tests for Settings helper properties."""

    def test_is_local_mode(self):
        """Test is_local_mode property."""
        local_settings = Settings(app_mode="local")
        assert local_settings.is_local_mode is True
        assert local_settings.is_full_mode is False

    def test_is_full_mode(self):
        """Test is_full_mode property."""
        full_settings = Settings(app_mode="full")
        assert full_settings.is_full_mode is True
        assert full_settings.is_local_mode is False

    def test_is_redis_memory(self):
        """Test is_redis_memory property."""
        redis_settings = Settings(memory_backend="redis", redis_url="redis://localhost")
        assert redis_settings.is_redis_memory is True
        assert redis_settings.is_local_memory is False

    def test_is_local_memory(self):
        """Test is_local_memory property."""
        local_settings = Settings(memory_backend="local")
        assert local_settings.is_local_memory is True
        assert local_settings.is_redis_memory is False

    def test_is_vault_secrets(self):
        """Test is_vault_secrets property."""
        vault_settings = Settings(
            secrets_backend="vault",
            vault_addr="http://localhost:8200",
            vault_token="token"
        )
        assert vault_settings.is_vault_secrets is True
        assert vault_settings.is_env_secrets is False

    def test_is_env_secrets(self):
        """Test is_env_secrets property."""
        env_settings = Settings(secrets_backend="env")
        assert env_settings.is_env_secrets is True
        assert env_settings.is_vault_secrets is False

    def test_directories(self):
        """Test directory properties."""
        with tempfile.TemporaryDirectory() as tmpdir:
            test_settings = Settings(data_dir=tmpdir)
            assert test_settings.sessions_dir == Path(tmpdir) / "sessions"
            assert test_settings.memory_dir == Path(tmpdir) / "memory"
            assert test_settings.queue_dir == Path(tmpdir) / "queue"
            assert test_settings.secrets_file == Path(tmpdir) / "secrets.json"


class TestSettingsDirectories:
    """Tests for directory management."""

    def test_ensure_directories_creates_structure(self):
        """Test that ensure_directories creates all required directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            test_settings = Settings(data_dir=tmpdir)
            test_settings.ensure_directories()

            assert test_settings.data_dir.exists()
            assert test_settings.sessions_dir.exists()
            assert test_settings.memory_dir.exists()
            assert test_settings.queue_dir.exists()
            assert (test_settings.queue_dir / "pending").exists()
            assert (test_settings.queue_dir / "processing").exists()
            assert (test_settings.queue_dir / "dlq").exists()
            assert (test_settings.queue_dir / "completed").exists()


class TestBackendSummary:
    """Tests for get_backend_summary."""

    def test_summary_contains_expected_keys(self):
        """Test that summary contains expected keys."""
        summary = settings.get_backend_summary()

        assert "app_mode" in summary
        assert "memory_backend" in summary
        assert "secrets_backend" in summary
        assert "data_dir" in summary
        assert "redis_url" in summary
        assert "database_url" in summary
        assert "vault_addr" in summary

    def test_summary_values_match_settings(self):
        """Test that summary values match settings."""
        test_settings = Settings(
            memory_backend="local",
            secrets_backend="env",
            data_dir="/tmp/test"
        )
        summary = test_settings.get_backend_summary()

        assert summary["memory_backend"] == "local"
        assert summary["secrets_backend"] == "env"
        assert summary["data_dir"] == "/tmp/test"


class TestEnvironmentVariables:
    """Tests for environment variable loading."""

    def test_env_var_loading(self, monkeypatch):
        """Test loading settings from environment variables."""
        monkeypatch.setenv("MEMORY_BACKEND", "redis")
        monkeypatch.setenv("REDIS_URL", "redis://test:6379")
        monkeypatch.setenv("SECRETS_BACKEND", "vault")
        monkeypatch.setenv("VAULT_ADDR", "http://vault:8200")
        monkeypatch.setenv("VAULT_TOKEN", "test-token")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")

        # Create fresh settings instance
        env_settings = Settings()

        assert env_settings.memory_backend == MemoryBackend.REDIS
        assert env_settings.redis_url == "redis://test:6379"
        assert env_settings.secrets_backend == SecretsBackend.VAULT
        assert env_settings.vault_addr == "http://vault:8200"
        assert env_settings.vault_token == "test-token"
        assert env_settings.log_level == "DEBUG"

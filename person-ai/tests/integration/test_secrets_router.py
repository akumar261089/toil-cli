"""Integration tests for secrets router.

Tests the secrets router which instantiates the correct backend
based on configuration.
"""

import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio

from ai_os.config import settings, SecretsBackend
from ai_os.secrets.router import (
    create_secrets_client,
    get_secrets_client,
    validate_secrets_backend,
    reset_secrets_client,
)
from ai_os.secrets.client import VaultBackend, EnvBackend


@pytest_asyncio.fixture(autouse=True)
async def reset_client():
    """Reset secrets client before each test."""
    reset_secrets_client()
    yield
    reset_secrets_client()


class TestEnvMode:
    """Tests for environment mode (local development)."""

    @pytest_asyncio.fixture
    async def env_settings(self):
        """Create settings for env mode."""
        original_backend = settings.secrets_backend
        settings.secrets_backend = SecretsBackend.ENV
        reset_secrets_client()

        yield settings

        settings.secrets_backend = original_backend
        reset_secrets_client()

    async def test_create_env_client(self, env_settings):
        """Test creating env secrets client."""
        client = create_secrets_client()
        assert isinstance(client, EnvBackend)

    async def test_get_env_client_caches(self, env_settings):
        """Test that get_secrets_client caches the client."""
        client1 = get_secrets_client()
        client2 = get_secrets_client()
        assert client1 is client2

    async def test_validate_env_backend(self, env_settings):
        """Test validating env backend."""
        result = await validate_secrets_backend()
        assert result["status"] == "ready"
        assert result["backend"] == "env"

    async def test_env_client_operations(self, env_settings, monkeypatch):
        """Test basic operations with env client."""
        monkeypatch.setenv("AIOS_TEST_SECRET", "secret_value")

        client = get_secrets_client()
        secret = await client.get("test/secret")
        assert secret.value == "secret_value"


class TestVaultMode:
    """Tests for Vault mode (requires Vault)."""

    @pytest_asyncio.fixture
    async def vault_settings(self):
        """Create settings for Vault mode if Vault is available."""
        vault_addr = os.environ.get("VAULT_ADDR")
        vault_token = os.environ.get("VAULT_TOKEN")

        if not vault_addr or not vault_token:
            pytest.skip("Vault not configured")

        # Check if Vault is actually available
        try:
            import hvac
            client = hvac.Client(url=vault_addr, token=vault_token)
            if not client.is_authenticated():
                pytest.skip("Vault not authenticated")
        except Exception:
            pytest.skip("Vault client not available")

        original_backend = settings.secrets_backend
        original_vault_addr = settings.vault_addr
        original_vault_token = settings.vault_token

        settings.secrets_backend = SecretsBackend.VAULT
        settings.vault_addr = vault_addr
        settings.vault_token = vault_token
        reset_secrets_client()

        yield settings

        settings.secrets_backend = original_backend
        settings.vault_addr = original_vault_addr
        settings.vault_token = original_vault_token
        reset_secrets_client()

    async def test_create_vault_client(self, vault_settings):
        """Test creating Vault secrets client."""
        client = create_secrets_client()
        assert isinstance(client, VaultBackend)

    async def test_validate_vault_backend(self, vault_settings):
        """Test validating Vault backend."""
        result = await validate_secrets_backend()
        assert result["status"] == "connected"
        assert result["backend"] == "vault"


class TestConfigurationErrors:
    """Tests for configuration error handling."""

    async def test_vault_without_addr_raises(self):
        """Test that Vault mode without VAULT_ADDR raises error."""
        original_backend = settings.secrets_backend
        original_vault_addr = settings.vault_addr
        original_vault_token = settings.vault_token

        try:
            settings.secrets_backend = SecretsBackend.VAULT
            settings.vault_addr = None
            settings.vault_token = "token"
            reset_secrets_client()

            with pytest.raises(ValueError) as exc_info:
                create_secrets_client()

            assert "VAULT_ADDR is required" in str(exc_info.value)
        finally:
            settings.secrets_backend = original_backend
            settings.vault_addr = original_vault_addr
            settings.vault_token = original_vault_token
            reset_secrets_client()

    async def test_vault_without_token_raises(self):
        """Test that Vault mode without VAULT_TOKEN raises error."""
        original_backend = settings.secrets_backend
        original_vault_addr = settings.vault_addr
        original_vault_token = settings.vault_token

        try:
            settings.secrets_backend = SecretsBackend.VAULT
            settings.vault_addr = "http://localhost:8200"
            settings.vault_token = None
            reset_secrets_client()

            with pytest.raises(ValueError) as exc_info:
                create_secrets_client()

            assert "VAULT_TOKEN is required" in str(exc_info.value)
        finally:
            settings.secrets_backend = original_backend
            settings.vault_addr = original_vault_addr
            settings.vault_token = original_vault_token
            reset_secrets_client()

    async def test_validate_vault_without_config_raises(self):
        """Test that validation fails without Vault config."""
        original_backend = settings.secrets_backend
        original_vault_addr = settings.vault_addr
        original_vault_token = settings.vault_token

        try:
            settings.secrets_backend = SecretsBackend.VAULT
            settings.vault_addr = None
            settings.vault_token = None
            reset_secrets_client()

            with pytest.raises(ValueError) as exc_info:
                await validate_secrets_backend()

            assert "VAULT_ADDR is required" in str(exc_info.value)
        finally:
            settings.secrets_backend = original_backend
            settings.vault_addr = original_vault_addr
            settings.vault_token = original_vault_token
            reset_secrets_client()

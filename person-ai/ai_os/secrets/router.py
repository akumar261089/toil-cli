"""Secrets backend router.

Provides factory functions to instantiate the correct secrets backend
based on configuration settings.
"""

from typing import Optional

import structlog

from ai_os.config import settings, SecretsBackend
from ai_os.secrets.client import SecretsClient, VaultBackend, EnvBackend, CachedSecretsClient

logger = structlog.get_logger()

# Module-level cache for client
_secrets_client: Optional[SecretsClient] = None


def create_secrets_client() -> SecretsClient:
    """Create secrets client based on configuration.

    Returns:
        SecretsClient instance (VaultBackend or EnvBackend)

    Raises:
        ConnectionError: If Vault is configured but not available
        ValueError: If configuration is invalid
    """
    if settings.secrets_backend == SecretsBackend.VAULT:
        if not settings.vault_addr or not settings.vault_token:
            raise ValueError(
                "VAULT_ADDR and VAULT_TOKEN are required when SECRETS_BACKEND=vault"
            )

        try:
            backend = VaultBackend(
                url=settings.vault_addr,
                token=settings.vault_token,
                mount_point="secret"
            )
            logger.info(
                "Vault secrets backend initialized",
                addr=settings.vault_addr
            )
            return backend
        except Exception as e:
            logger.error("Failed to initialize Vault backend", error=str(e))
            raise ConnectionError(f"Vault secrets backend not available: {e}")

    elif settings.secrets_backend == SecretsBackend.ENV:
        backend = EnvBackend(prefix="AIOS_")
        logger.info("Environment secrets backend initialized")
        return backend

    else:
        raise ValueError(f"Unknown secrets backend: {settings.secrets_backend}")


def get_secrets_client() -> SecretsClient:
    """Get or create secrets client.

    Returns:
        SecretsClient instance
    """
    global _secrets_client

    if _secrets_client is None:
        _secrets_client = create_secrets_client()
        logger.info(
            "Secrets client ready",
            backend=settings.secrets_backend.value
        )

    return _secrets_client


def create_cached_secrets_client(
    ttl_seconds: int = 900
) -> CachedSecretsClient:
    """Create a cached wrapper around the secrets client.

    Args:
        ttl_seconds: Cache TTL in seconds (default: 15 minutes)

    Returns:
        CachedSecretsClient instance
    """
    backend = create_secrets_client()
    return CachedSecretsClient(backend, ttl_seconds=ttl_seconds)


async def validate_secrets_backend() -> dict:
    """Validate that the configured secrets backend is available.

    Returns:
        Dict with validation results

    Raises:
        ConnectionError: If Vault is configured but not available
    """
    result = {
        "backend": settings.secrets_backend.value,
        "status": "unknown"
    }

    if settings.secrets_backend == SecretsBackend.VAULT:
        try:
            client = create_secrets_client()
            # Try to access Vault to verify connection
            # The VaultBackend constructor already validates the token
            result["status"] = "connected"
            result["details"] = f"Connected to Vault at {settings.vault_addr}"
            logger.info("Vault secrets backend validated")
        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            raise ConnectionError(f"Vault secrets backend not available: {e}")
    else:
        result["status"] = "ready"
        result["details"] = "Using environment variables"
        logger.info("Environment secrets backend validated")

    return result


def reset_secrets_client() -> None:
    """Reset secrets client cache.

    Useful for testing to ensure fresh clients.
    """
    global _secrets_client
    _secrets_client = None
    logger.debug("Secrets client cache reset")

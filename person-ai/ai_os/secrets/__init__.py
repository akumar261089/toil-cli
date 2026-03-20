"""Secrets module.

Provides secure secret storage with support for:
- Vault backend (production): HashiCorp Vault for secure secret management
- Environment backend (local dev): Environment variables for development
"""

from ai_os.secrets.client import (
    SecretsClient,
    SecretValue,
    VaultBackend,
    EnvBackend,
    CachedSecretsClient,
    LogSanitizer,
)
from ai_os.secrets.router import (
    create_secrets_client,
    get_secrets_client,
    create_cached_secrets_client,
    validate_secrets_backend,
    reset_secrets_client,
)

__all__ = [
    # Client classes
    "SecretsClient",
    "SecretValue",
    "VaultBackend",
    "EnvBackend",
    "CachedSecretsClient",
    "LogSanitizer",
    # Router functions
    "create_secrets_client",
    "get_secrets_client",
    "create_cached_secrets_client",
    "validate_secrets_backend",
    "reset_secrets_client",
]

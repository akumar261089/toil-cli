"""Backend type definitions for AI OS configuration.

Defines enums for selecting different backend implementations
for memory and secrets storage.
"""

from enum import Enum


class MemoryBackend(str, Enum):
    """Memory storage backend options.

    REDIS: Uses Redis for Tier 1 (working) memory and PostgreSQL for Tier 2 (session) memory.
           Requires external Redis and PostgreSQL services.

    LOCAL: Uses file-based JSON storage for both tiers.
           Suitable for local development with no external dependencies.
    """
    REDIS = "redis"
    LOCAL = "local"


class SecretsBackend(str, Enum):
    """Secrets storage backend options.

    VAULT: Uses HashiCorp Vault for secure secret storage.
           Requires Vault server to be running.

    ENV: Uses environment variables for secret storage.
         Suitable for local development.
    """
    VAULT = "vault"
    ENV = "env"


class AppEnvironment(str, Enum):
    """Application environment types.

    Used to determine default configurations and behavior.
    """
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"

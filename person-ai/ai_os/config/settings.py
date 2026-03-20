"""Application configuration settings.

Provides centralized configuration management using pydantic-settings.
Supports two modes:
- LOCAL: File-based storage only, no external dependencies
- FULL: Redis + PostgreSQL for production deployments
"""

from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ai_os.config.backends import MemoryBackend, SecretsBackend, AppEnvironment


class AppMode(str, Enum):
    """Application operating mode.

    LOCAL: Uses file-based storage only. Suitable for development and
           single-instance deployments. No Redis or external services required.

    FULL: Uses Redis for working memory and task queues. Requires Redis
          server and PostgreSQL. Suitable for production deployments.
    """
    LOCAL = "local"
    FULL = "full"


class Settings(BaseSettings):
    """AI OS application settings.

    All settings can be configured via environment variables.
    See .env.local and .env.full for examples.

    Attributes:
        app_mode: Operating mode (local or full)
        memory_backend: Memory storage backend (redis or local)
        secrets_backend: Secrets storage backend (vault or env)
        redis_url: Redis connection URL (required in full mode)
        database_url: Database connection URL
        data_dir: Directory for file-based storage in local mode
        log_level: Logging level
        app_env: Application environment (development, staging, production)
        jwt_secret: Secret key for JWT token signing
        vault_addr: HashiCorp Vault address (optional)
        vault_token: HashiCorp Vault token (optional)
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Mode Configuration
    app_mode: AppMode = Field(
        default=AppMode.LOCAL,
        description="Application operating mode: 'local' for file-based, 'full' for Redis",
    )

    # Backend Selection
    memory_backend: MemoryBackend = Field(
        default=MemoryBackend.LOCAL,
        description="Memory storage backend: 'redis' or 'local'",
    )

    secrets_backend: SecretsBackend = Field(
        default=SecretsBackend.ENV,
        description="Secrets storage backend: 'vault' or 'env'",
    )

    # External Services
    redis_url: Optional[str] = Field(
        default=None,
        description="Redis connection URL (required when MEMORY_BACKEND=redis)",
    )

    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/ai_os.db",
        description="Database connection URL. SQLite for local, PostgreSQL for full",
    )

    # File Storage
    data_dir: Path = Field(
        default=Path("./data"),
        description="Directory for file-based storage (sessions, queue, etc.)",
    )

    # Application Settings
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)",
    )

    app_env: AppEnvironment = Field(
        default=AppEnvironment.DEVELOPMENT,
        description="Application environment",
    )

    jwt_secret: str = Field(
        default="dev-jwt-secret-change-in-production",
        description="Secret key for JWT token signing",
    )

    # Optional Vault Integration
    vault_addr: Optional[str] = Field(
        default=None,
        description="HashiCorp Vault address (required when SECRETS_BACKEND=vault)",
    )

    vault_token: Optional[str] = Field(
        default=None,
        description="HashiCorp Vault token (required when SECRETS_BACKEND=vault)",
    )

    # Memory Settings
    memory_default_ttl: int = Field(
        default=3600,
        description="Default TTL in seconds for memory entries",
    )

    memory_max_size: int = Field(
        default=2 * 1024 * 1024,  # 2MB
        description="Maximum size for a single memory value in bytes",
    )

    @field_validator("app_mode", mode="before")
    @classmethod
    def validate_app_mode(cls, v: str) -> AppMode:
        """Validate and convert app_mode string to enum."""
        if isinstance(v, str):
            v = v.lower().strip()
            if v == "local":
                return AppMode.LOCAL
            elif v == "full":
                return AppMode.FULL
            raise ValueError(f"Invalid app_mode: {v}. Must be 'local' or 'full'")
        return v

    @field_validator("memory_backend", mode="before")
    @classmethod
    def validate_memory_backend(cls, v: str) -> MemoryBackend:
        """Validate and convert memory_backend string to enum."""
        if isinstance(v, str):
            v = v.lower().strip()
            if v == "redis":
                return MemoryBackend.REDIS
            elif v == "local":
                return MemoryBackend.LOCAL
            raise ValueError(f"Invalid memory_backend: {v}. Must be 'redis' or 'local'")
        return v

    @field_validator("secrets_backend", mode="before")
    @classmethod
    def validate_secrets_backend(cls, v: str) -> SecretsBackend:
        """Validate and convert secrets_backend string to enum."""
        if isinstance(v, str):
            v = v.lower().strip()
            if v == "vault":
                return SecretsBackend.VAULT
            elif v == "env":
                return SecretsBackend.ENV
            raise ValueError(f"Invalid secrets_backend: {v}. Must be 'vault' or 'env'")
        return v

    @field_validator("app_env", mode="before")
    @classmethod
    def validate_app_env(cls, v: str) -> AppEnvironment:
        """Validate and convert app_env string to enum."""
        if isinstance(v, str):
            v = v.lower().strip()
            if v == "development" or v == "dev":
                return AppEnvironment.DEVELOPMENT
            elif v == "staging" or v == "stage":
                return AppEnvironment.STAGING
            elif v == "production" or v == "prod":
                return AppEnvironment.PRODUCTION
            raise ValueError(f"Invalid app_env: {v}. Must be 'development', 'staging', or 'production'")
        return v

    @field_validator("data_dir", mode="before")
    @classmethod
    def validate_data_dir(cls, v: str | Path) -> Path:
        """Ensure data_dir is a Path."""
        return Path(v) if isinstance(v, str) else v

    @model_validator(mode="after")
    def validate_backend_requirements(self) -> "Settings":
        """Validate that required configuration is present for selected backends."""
        # Validate Redis requirements
        if self.memory_backend == MemoryBackend.REDIS:
            if not self.redis_url:
                raise ValueError(
                    "REDIS_URL is required when MEMORY_BACKEND=redis. "
                    "Set REDIS_URL or switch to MEMORY_BACKEND=local"
                )

        # Validate Vault requirements
        if self.secrets_backend == SecretsBackend.VAULT:
            if not self.vault_addr:
                raise ValueError(
                    "VAULT_ADDR is required when SECRETS_BACKEND=vault. "
                    "Set VAULT_ADDR or switch to SECRETS_BACKEND=env"
                )
            if not self.vault_token:
                raise ValueError(
                    "VAULT_TOKEN is required when SECRETS_BACKEND=vault. "
                    "Set VAULT_TOKEN or switch to SECRETS_BACKEND=env"
                )

        return self

    def model_post_init(self, __context: dict) -> None:
        """Post-initialization validation."""
        # Ensure data directory exists
        self.data_dir.mkdir(parents=True, exist_ok=True)

    @property
    def is_local_mode(self) -> bool:
        """Check if running in local mode."""
        return self.app_mode == AppMode.LOCAL

    @property
    def is_full_mode(self) -> bool:
        """Check if running in full mode."""
        return self.app_mode == AppMode.FULL

    @property
    def is_redis_memory(self) -> bool:
        """Check if using Redis for memory."""
        return self.memory_backend == MemoryBackend.REDIS

    @property
    def is_local_memory(self) -> bool:
        """Check if using file-based memory."""
        return self.memory_backend == MemoryBackend.LOCAL

    @property
    def is_vault_secrets(self) -> bool:
        """Check if using Vault for secrets."""
        return self.secrets_backend == SecretsBackend.VAULT

    @property
    def is_env_secrets(self) -> bool:
        """Check if using environment for secrets."""
        return self.secrets_backend == SecretsBackend.ENV

    @property
    def sessions_dir(self) -> Path:
        """Get sessions storage directory."""
        return self.data_dir / "sessions"

    @property
    def memory_dir(self) -> Path:
        """Get memory storage directory (for file-based backend)."""
        return self.data_dir / "memory"

    @property
    def queue_dir(self) -> Path:
        """Get queue storage directory."""
        return self.data_dir / "queue"

    @property
    def secrets_file(self) -> Path:
        """Get secrets file path (for local development)."""
        return self.data_dir / "secrets.json"

    def ensure_directories(self) -> None:
        """Create all required data directories."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.queue_dir.mkdir(parents=True, exist_ok=True)
        (self.queue_dir / "pending").mkdir(exist_ok=True)
        (self.queue_dir / "processing").mkdir(exist_ok=True)
        (self.queue_dir / "dlq").mkdir(exist_ok=True)
        (self.queue_dir / "completed").mkdir(exist_ok=True)

    def get_backend_summary(self) -> dict:
        """Get a summary of configured backends for logging."""
        return {
            "app_mode": self.app_mode.value,
            "memory_backend": self.memory_backend.value,
            "secrets_backend": self.secrets_backend.value,
            "data_dir": str(self.data_dir),
            "redis_url": self.redis_url if self.redis_url else None,
            "database_url": self.database_url,
            "vault_addr": self.vault_addr if self.vault_addr else None,
        }


# Global settings instance
settings = Settings()

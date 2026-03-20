"""Secrets client ABC and implementations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
import os

import hvac
import structlog

from ai_os.core.exceptions import SecretNotFoundError, SecretExpiredError

logger = structlog.get_logger()


@dataclass
class SecretValue:
    """Secret value with metadata."""
    value: str
    expires_at: datetime | None = None

    def is_expired(self) -> bool:
        """Check if secret has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at


class SecretsClient(ABC):
    """Abstract base class for secrets clients."""

    @abstractmethod
    async def get(self, name: str) -> SecretValue:
        """Get a secret by name.

        Args:
            name: The secret path/name

        Returns:
            SecretValue containing the secret

        Raises:
            SecretNotFoundError: If secret doesn't exist
            SecretExpiredError: If secret has expired
        """
        pass

    @abstractmethod
    async def set(self, name: str, value: str, ttl: int | None = None) -> None:
        """Set a secret value.

        Args:
            name: The secret path/name
            value: The secret value
            ttl: Optional TTL in seconds
        """
        pass


class VaultBackend(SecretsClient):
    """HashiCorp Vault backend for secrets."""

    def __init__(
        self,
        url: str,
        token: str,
        mount_point: str = "secret",
        token_renewal_buffer: int = 300  # Renew 5 min before expiry
    ):
        self.client = hvac.Client(url=url, token=token)
        self.mount_point = mount_point
        self.token_renewal_buffer = token_renewal_buffer
        self._token_expiry: datetime | None = None
        self._last_token_check: datetime | None = None

        logger.info(
            "Vault backend initialized",
            url=url,
            mount_point=mount_point
        )

    async def _ensure_token_valid(self) -> None:
        """Check and renew token if needed."""
        now = datetime.utcnow()

        # Check token every 60 seconds
        if self._last_token_check and (now - self._last_token_check).seconds < 60:
            return

        self._last_token_check = now

        try:
            # Get token lookup
            token_info = self.client.auth.token.lookup_self()
            ttl = token_info.get("data", {}).get("ttl", 0)

            if ttl < self.token_renewal_buffer:
                logger.info("Renewing Vault token", ttl=ttl)
                self.client.auth.token.renew_self()
                logger.info("Vault token renewed successfully")

        except Exception as e:
            logger.error("Failed to check/renew Vault token", error=str(e))
            raise

    async def get(self, name: str) -> SecretValue:
        """Get secret from Vault."""
        await self._ensure_token_valid()

        try:
            # Parse path: env/service/key -> secret/data/env/service/key
            path = name.strip("/")

            response = self.client.secrets.kv.v2.read_secret_version(
                path=path,
                mount_point=self.mount_point
            )

            data = response.get("data", {}).get("data", {})
            metadata = response.get("data", {}).get("metadata", {})

            # Get the actual secret value
            if "value" in data:
                secret_value = data["value"]
            else:
                # Return the whole data dict as JSON string
                import json
                secret_value = json.dumps(data)

            # Parse deletion time if present
            expires_at = None
            if "deletion_time" in metadata and metadata["deletion_time"]:
                try:
                    expires_at = datetime.fromisoformat(metadata["deletion_time"].replace("Z", "+00:00"))
                except ValueError:
                    pass

            logger.debug("Secret retrieved from Vault", secret_name=name)
            return SecretValue(value=secret_value, expires_at=expires_at)

        except hvac.exceptions.InvalidPath:
            logger.warning("Secret not found in Vault", secret_name=name)
            raise SecretNotFoundError(name)
        except Exception as e:
            logger.error("Failed to get secret from Vault", secret_name=name, error=str(e))
            raise

    async def set(self, name: str, value: str, ttl: int | None = None) -> None:
        """Set secret in Vault."""
        await self._ensure_token_valid()

        try:
            path = name.strip("/")

            self.client.secrets.kv.v2.create_or_update_secret(
                path=path,
                secret={"value": value},
                mount_point=self.mount_point
            )

            logger.info("Secret set in Vault", secret_name=name)

        except Exception as e:
            logger.error("Failed to set secret in Vault", secret_name=name, error=str(e))
            raise


class EnvBackend(SecretsClient):
    """Environment variable backend for local development."""

    def __init__(self, prefix: str = "AIOS_"):
        self.prefix = prefix
        self._cache: dict[str, SecretValue] = {}
        logger.info("Env backend initialized", prefix=prefix)

    def _env_key(self, name: str) -> str:
        """Convert secret path to env var key.

        e.g., dev/anthropic/api_key -> AIOS_DEV_ANTHROPIC_API_KEY
        """
        # Replace / with _ and uppercase
        env_key = name.replace("/", "_").upper()
        return f"{self.prefix}{env_key}"

    async def get(self, name: str) -> SecretValue:
        """Get secret from environment."""
        # Check cache first
        if name in self._cache:
            cached = self._cache[name]
            if not cached.is_expired():
                return cached
            del self._cache[name]

        env_key = self._env_key(name)
        value = os.environ.get(env_key)

        if value is None:
            # Try without prefix as fallback
            value = os.environ.get(name.replace("/", "_").upper())

        if value is None:
            logger.warning("Secret not found in environment", secret_name=name, env_key=env_key)
            raise SecretNotFoundError(name)

        secret = SecretValue(value=value)
        self._cache[name] = secret
        return secret

    async def set(self, name: str, value: str, ttl: int | None = None) -> None:
        """Set secret in environment (for testing only)."""
        env_key = self._env_key(name)
        os.environ[env_key] = value

        expires_at = None
        if ttl:
            expires_at = datetime.utcnow() + timedelta(seconds=ttl)

        self._cache[name] = SecretValue(value=value, expires_at=expires_at)
        logger.info("Secret set in environment", secret_name=name)


class CachedSecretsClient(SecretsClient):
    """Wrapper that adds caching to any SecretsClient."""

    def __init__(
        self,
        backend: SecretsClient,
        ttl_seconds: int = 900  # 15 minutes
    ):
        self.backend = backend
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, tuple[SecretValue, datetime]] = {}
        self._hits = 0
        self._misses = 0

        logger.info(
            "Cached secrets client initialized",
            ttl_seconds=ttl_seconds
        )

    def _is_cached_valid(self, name: str) -> bool:
        """Check if cached value is still valid."""
        if name not in self._cache:
            return False

        value, fetched_at = self._cache[name]

        # Check if TTL expired
        if (datetime.utcnow() - fetched_at).seconds > self.ttl_seconds:
            return False

        # Check if secret itself expired
        if value.is_expired():
            return False

        return True

    async def get(self, name: str) -> SecretValue:
        """Get secret with caching."""
        if self._is_cached_valid(name):
            self._hits += 1
            logger.debug("Secret cache hit", secret_name=name)
            return self._cache[name][0]

        self._misses += 1
        logger.debug("Secret cache miss", secret_name=name)

        value = await self.backend.get(name)
        self._cache[name] = (value, datetime.utcnow())
        return value

    async def set(self, name: str, value: str, ttl: int | None = None) -> None:
        """Set secret and invalidate cache."""
        await self.backend.set(name, value, ttl)

        # Update cache
        expires_at = None
        if ttl:
            expires_at = datetime.utcnow() + timedelta(seconds=ttl)

        self._cache[name] = (SecretValue(value=value, expires_at=expires_at), datetime.utcnow())

    def get_cache_stats(self) -> dict:
        """Get cache statistics."""
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": hit_rate,
            "size": len(self._cache)
        }

    def invalidate(self, name: str | None = None) -> None:
        """Invalidate cache entry or all entries."""
        if name:
            self._cache.pop(name, None)
            logger.debug("Cache invalidated for secret", secret_name=name)
        else:
            self._cache.clear()
            logger.debug("Cache invalidated for all secrets")


class LogSanitizer:
    """Log sanitizer to redact secrets from log output."""

    SECRET_PATTERNS = [
        r"[a-zA-Z0-9_-]*(api[_-]?key|apikey)[a-zA-Z0-9_-]*",
        r"[a-zA-Z0-9_-]*(secret|token|password|auth)[a-zA-Z0-9_-]*",
        r"sk-[a-zA-Z0-9]{20,}",  # OpenAI key pattern
        r"[a-zA-Z0-9]{32,}",  # Generic long token
    ]

    def __init__(self):
        import re
        self.patterns = [re.compile(p, re.IGNORECASE) for p in self.SECRET_PATTERNS]

    def sanitize(self, text: str) -> str:
        """Sanitize text by redacting potential secrets."""
        result = text
        for pattern in self.patterns:
            result = pattern.sub("***REDACTED***", result)
        return result

    def sanitize_dict(self, data: dict) -> dict:
        """Sanitize dictionary values."""
        result = {}
        for key, value in data.items():
            # Check if key suggests this is a secret
            lower_key = key.lower()
            if any(term in lower_key for term in ["secret", "key", "token", "password", "auth"]):
                result[key] = "***REDACTED***"
            elif isinstance(value, str):
                result[key] = self.sanitize(value)
            elif isinstance(value, dict):
                result[key] = self.sanitize_dict(value)
            else:
                result[key] = value
        return result

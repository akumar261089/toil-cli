"""Tests for secrets client."""

import pytest
import os
from datetime import datetime, timedelta

from ai_os.secrets.client import (
    SecretValue,
    EnvBackend,
    CachedSecretsClient,
    LogSanitizer
)
from ai_os.core.exceptions import SecretNotFoundError


class TestSecretValue:
    """Tests for SecretValue dataclass."""

    def test_no_expiration(self):
        """Test secret without expiration."""
        secret = SecretValue(value="test")
        assert secret.is_expired() is False

    def test_not_expired(self):
        """Test secret not expired."""
        future = datetime.utcnow() + timedelta(hours=1)
        secret = SecretValue(value="test", expires_at=future)
        assert secret.is_expired() is False

    def test_expired(self):
        """Test expired secret."""
        past = datetime.utcnow() - timedelta(hours=1)
        secret = SecretValue(value="test", expires_at=past)
        assert secret.is_expired() is True


class TestEnvBackend:
    """Tests for environment backend."""

    @pytest.mark.asyncio
    async def test_get_existing_secret(self):
        """Test getting existing secret."""
        os.environ["AIOS_TEST_KEY"] = "secret_value"
        backend = EnvBackend()

        secret = await backend.get("test/key")
        assert secret.value == "secret_value"

        del os.environ["AIOS_TEST_KEY"]

    @pytest.mark.asyncio
    async def test_get_nonexistent_secret(self):
        """Test getting nonexistent secret."""
        backend = EnvBackend()

        with pytest.raises(SecretNotFoundError):
            await backend.get("nonexistent/key")

    @pytest.mark.asyncio
    async def test_set_secret(self):
        """Test setting secret."""
        backend = EnvBackend()

        await backend.set("new/key", "new_value")

        assert os.environ["AIOS_NEW_KEY"] == "new_value"
        del os.environ["AIOS_NEW_KEY"]

    @pytest.mark.asyncio
    async def test_caching(self):
        """Test secret caching."""
        os.environ["AIOS_CACHED_KEY"] = "cached_value"
        backend = EnvBackend()

        # First get
        secret1 = await backend.get("cached/key")
        # Second get (from cache)
        secret2 = await backend.get("cached/key")

        assert secret1.value == secret2.value

        del os.environ["AIOS_CACHED_KEY"]


class TestCachedSecretsClient:
    """Tests for cached secrets client."""

    @pytest.mark.asyncio
    async def test_cache_hit(self):
        """Test cache hit."""
        backend = EnvBackend()
        await backend.set("test/key", "test_value")

        cached = CachedSecretsClient(backend, ttl_seconds=60)

        # First call - cache miss
        await cached.get("test/key")
        assert cached._misses == 1
        assert cached._hits == 0

        # Second call - cache hit
        await cached.get("test/key")
        assert cached._misses == 1
        assert cached._hits == 1

    @pytest.mark.asyncio
    async def test_cache_expiration(self):
        """Test cache expiration."""
        backend = EnvBackend()
        await backend.set("expiring/key", "expiring_value")

        cached = CachedSecretsClient(backend, ttl_seconds=0)

        # First call
        await cached.get("expiring/key")

        # Second call (immediately, cache expired)
        await cached.get("expiring/key")

        assert cached._misses == 2

    @pytest.mark.asyncio
    async def test_invalidate(self):
        """Test cache invalidation."""
        backend = EnvBackend()
        await backend.set("invalidate/key", "value")

        cached = CachedSecretsClient(backend, ttl_seconds=60)

        # Populate cache
        await cached.get("invalidate/key")

        # Invalidate
        cached.invalidate("invalidate/key")

        # Next call should be miss
        await cached.get("invalidate/key")
        assert cached._misses == 2

    @pytest.mark.asyncio
    async def test_invalidate_all(self):
        """Test invalidating all cache."""
        backend = EnvBackend()
        await backend.set("key1", "value1")
        await backend.set("key2", "value2")

        cached = CachedSecretsClient(backend, ttl_seconds=60)

        # Populate cache
        await cached.get("key1")
        await cached.get("key2")

        # Invalidate all
        cached.invalidate()

        assert len(cached._cache) == 0

    def test_cache_stats(self):
        """Test cache statistics."""
        backend = EnvBackend()
        cached = CachedSecretsClient(backend, ttl_seconds=60)

        cached._hits = 3
        cached._misses = 1

        stats = cached.get_cache_stats()
        assert stats["hits"] == 3
        assert stats["misses"] == 1
        assert stats["hit_rate"] == 0.75


class TestLogSanitizer:
    """Tests for log sanitizer."""

    def test_sanitize_api_key(self):
        """Test sanitizing API key."""
        sanitizer = LogSanitizer()
        text = "api_key=sk-1234567890abcdef"
        result = sanitizer.sanitize(text)
        assert "***REDACTED***" in result

    def test_sanitize_secret(self):
        """Test sanitizing secret."""
        sanitizer = LogSanitizer()
        text = "my_secret=super_secret_value"
        result = sanitizer.sanitize(text)
        assert "***REDACTED***" in result

    def test_sanitize_dict(self):
        """Test sanitizing dictionary."""
        sanitizer = LogSanitizer()
        data = {
            "username": "admin",
            "password": "secret123",
            "api_key": "sk-12345"
        }
        result = sanitizer.sanitize_dict(data)
        assert result["username"] == "admin"
        assert result["password"] == "***REDACTED***"
        assert result["api_key"] == "***REDACTED***"

    def test_sanitize_nested_dict(self):
        """Test sanitizing nested dictionary."""
        sanitizer = LogSanitizer()
        data = {
            "user": {
                "name": "admin",
                "token": "abc123"
            }
        }
        result = sanitizer.sanitize_dict(data)
        assert result["user"]["name"] == "admin"
        assert result["user"]["token"] == "***REDACTED***"

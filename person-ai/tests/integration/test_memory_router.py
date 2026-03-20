"""Integration tests for memory router.

Tests the memory router which instantiates the correct backend
based on configuration.
"""

import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio

from ai_os.config import settings, MemoryBackend
from ai_os.memory.router import (
    create_tier1_memory,
    create_tier2_memory,
    get_tier1_memory,
    get_tier2_memory,
    validate_memory_backends,
    close_memory_connections,
    reset_memory_clients,
)
from ai_os.memory.tier1 import Tier1Memory
from ai_os.memory.tier2 import Tier2Memory
from ai_os.memory.file_backend import FileMemoryBackend


@pytest_asyncio.fixture(autouse=True)
async def reset_clients():
    """Reset memory clients before each test."""
    reset_memory_clients()
    yield
    await close_memory_connections()
    reset_memory_clients()


class TestLocalMode:
    """Tests for local mode (file-based) memory."""

    @pytest_asyncio.fixture
    async def local_settings(self):
        """Create settings for local mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            original_backend = settings.memory_backend
            original_data_dir = settings.data_dir

            settings.memory_backend = MemoryBackend.LOCAL
            settings.data_dir = Path(tmpdir)
            settings.ensure_directories()

            yield settings

            # Restore original settings
            settings.memory_backend = original_backend
            settings.data_dir = original_data_dir
            reset_memory_clients()

    async def test_create_tier1_local(self, local_settings):
        """Test creating Tier 1 memory in local mode."""
        client = await create_tier1_memory()
        assert isinstance(client, FileMemoryBackend)

    async def test_create_tier2_local(self, local_settings):
        """Test creating Tier 2 memory in local mode."""
        client = await create_tier2_memory()
        assert isinstance(client, FileMemoryBackend)

    async def test_tier1_and_tier2_separate(self, local_settings):
        """Test that Tier 1 and Tier 2 use separate directories."""
        tier1 = await create_tier1_memory()
        tier2 = await create_tier2_memory()

        # They should be different instances
        assert tier1 is not tier2

        # Tier 2 should be in a subdirectory
        assert "tier2" in str(tier2.base_dir)

    async def test_get_tier1_caches_client(self, local_settings):
        """Test that get_tier1_memory caches the client."""
        client1 = await get_tier1_memory()
        client2 = await get_tier1_memory()
        assert client1 is client2

    async def test_get_tier2_caches_client(self, local_settings):
        """Test that get_tier2_memory caches the client."""
        client1 = await get_tier2_memory()
        client2 = await get_tier2_memory()
        assert client1 is client2

    async def test_validate_local_backends(self, local_settings):
        """Test validating local backends."""
        results = await validate_memory_backends()

        assert results["tier1"]["status"] == "ready"
        assert results["tier2"]["status"] == "ready"
        assert "file" in results["tier1"]["details"].lower()

    async def test_local_mode_operations(self, local_settings):
        """Test basic operations in local mode."""
        tier1 = await get_tier1_memory()

        # Set and get
        await tier1.set("session1", "ns1", "key1", "value1", ttl=3600)
        result = await tier1.get("session1", "ns1", "key1")
        assert result == "value1"

        # Delete
        deleted = await tier1.delete("session1", "ns1", "key1")
        assert deleted is True
        assert await tier1.get("session1", "ns1", "key1") is None


class TestRedisMode:
    """Tests for Redis mode memory (requires Redis)."""

    @pytest_asyncio.fixture
    async def redis_settings(self):
        """Create settings for Redis mode if Redis is available."""
        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")

        # Check if Redis is available
        try:
            import redis.asyncio as redis
            r = redis.from_url(redis_url, socket_connect_timeout=2)
            await r.ping()
            await r.close()
            redis_available = True
        except Exception:
            redis_available = False

        if not redis_available:
            pytest.skip("Redis not available")

        original_backend = settings.memory_backend
        original_redis_url = settings.redis_url

        settings.memory_backend = MemoryBackend.REDIS
        settings.redis_url = redis_url

        yield settings

        # Restore original settings
        settings.memory_backend = original_backend
        settings.redis_url = original_redis_url
        reset_memory_clients()

    async def test_create_tier1_redis(self, redis_settings):
        """Test creating Tier 1 memory in Redis mode."""
        client = await create_tier1_memory()
        assert isinstance(client, Tier1Memory)

    async def test_create_tier2_redis(self, redis_settings):
        """Test creating Tier 2 memory in Redis mode."""
        # Note: This requires a database URL to be configured
        if "sqlite" not in settings.database_url and "postgresql" not in settings.database_url:
            pytest.skip("Database not configured for Tier 2")

        client = await create_tier2_memory()
        assert isinstance(client, Tier2Memory)

    async def test_validate_redis_backends(self, redis_settings):
        """Test validating Redis backends."""
        results = await validate_memory_backends()

        assert results["tier1"]["status"] == "connected"
        assert "redis" in results["tier1"]["details"].lower()


class TestConfigurationErrors:
    """Tests for configuration error handling."""

    async def test_redis_without_url_raises(self):
        """Test that Redis mode without URL raises error."""
        original_backend = settings.memory_backend
        original_redis_url = settings.redis_url

        try:
            settings.memory_backend = MemoryBackend.REDIS
            settings.redis_url = None
            reset_memory_clients()

            with pytest.raises(ValueError) as exc_info:
                await create_tier1_memory()

            assert "REDIS_URL is required" in str(exc_info.value)
        finally:
            settings.memory_backend = original_backend
            settings.redis_url = original_redis_url
            reset_memory_clients()

    async def test_validate_redis_without_url_raises(self):
        """Test that validation fails without Redis URL."""
        original_backend = settings.memory_backend
        original_redis_url = settings.redis_url

        try:
            settings.memory_backend = MemoryBackend.REDIS
            settings.redis_url = None
            reset_memory_clients()

            with pytest.raises(ConnectionError) as exc_info:
                await validate_memory_backends()

            assert "REDIS_URL is required" in str(exc_info.value)
        finally:
            settings.memory_backend = original_backend
            settings.redis_url = original_redis_url
            reset_memory_clients()


class TestMemoryRouterIntegration:
    """Integration tests for memory router with actual operations."""

    @pytest_asyncio.fixture
    async def local_client(self):
        """Create a local file-based memory client."""
        with tempfile.TemporaryDirectory() as tmpdir:
            original_backend = settings.memory_backend
            original_data_dir = settings.data_dir

            settings.memory_backend = MemoryBackend.LOCAL
            settings.data_dir = Path(tmpdir)
            settings.ensure_directories()
            reset_memory_clients()

            tier1 = await get_tier1_memory()
            tier2 = await get_tier2_memory()

            yield tier1, tier2

            await close_memory_connections()
            settings.memory_backend = original_backend
            settings.data_dir = original_data_dir
            reset_memory_clients()

    async def test_tier1_ttl_behavior(self, local_client):
        """Test Tier 1 TTL behavior."""
        tier1, _ = local_client

        # Set with TTL
        await tier1.set("s", "ns", "key", "value", ttl=3600)
        ttl = await tier1.get_ttl("s", "ns", "key")
        assert ttl > 0

    async def test_tier2_no_ttl(self, local_client):
        """Test that Tier 2 has no TTL (persistent)."""
        _, tier2 = local_client

        # Set without TTL
        await tier2.set("s", "ns", "key", "value")
        ttl = await tier2.get_ttl("s", "ns", "key")
        assert ttl == -1  # No TTL

    async def test_cross_tier_isolation(self, local_client):
        """Test that Tier 1 and Tier 2 are isolated."""
        tier1, tier2 = local_client

        # Same key in both tiers
        await tier1.set("s", "ns", "key", "tier1_value", ttl=3600)
        await tier2.set("s", "ns", "key", "tier2_value")

        # Should get different values
        assert await tier1.get("s", "ns", "key") == "tier1_value"
        assert await tier2.get("s", "ns", "key") == "tier2_value"

    async def test_session_isolation(self, local_client):
        """Test session isolation."""
        tier1, _ = local_client

        await tier1.set("session1", "ns", "key", "value1", ttl=3600)
        await tier1.set("session2", "ns", "key", "value2", ttl=3600)

        assert await tier1.get("session1", "ns", "key") == "value1"
        assert await tier1.get("session2", "ns", "key") == "value2"

    async def test_clear_session(self, local_client):
        """Test clearing a session."""
        tier1, tier2 = local_client

        await tier1.set("session1", "ns1", "key1", "value1", ttl=3600)
        await tier1.set("session1", "ns2", "key2", "value2", ttl=3600)
        await tier2.set("session1", "ns1", "key3", "value3")

        # Clear only Tier 1
        count = await tier1.clear_session("session1")
        assert count == 2

        # Tier 1 should be empty
        assert await tier1.get("session1", "ns1", "key1") is None
        assert await tier1.get("session1", "ns2", "key2") is None

        # Tier 2 should still have data
        assert await tier2.get("session1", "ns1", "key3") == "value3"

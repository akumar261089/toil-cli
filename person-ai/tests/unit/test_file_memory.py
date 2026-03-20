"""Tests for file-based memory backend.

Tests the FileMemoryBackend class which provides file-based storage
for local development mode.
"""

import asyncio
import json
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_os.memory.file_backend import FileMemoryBackend
from ai_os.core.exceptions import MissingTTLError, MemorySizeExceededError


@pytest.fixture
def temp_memory_dir():
    """Create a temporary directory for memory storage."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
async def memory_backend(temp_memory_dir):
    """Create a FileMemoryBackend instance."""
    backend = FileMemoryBackend(
        base_dir=temp_memory_dir,
        default_ttl=3600,
        max_size=1024 * 1024  # 1MB for testing
    )
    return backend


class TestFileMemoryBasic:
    """Tests for basic file memory operations."""

    @pytest.mark.asyncio
    async def test_set_and_get(self, memory_backend):
        """Test setting and getting a value."""
        await memory_backend.set("session1", "namespace1", "key1", "value1", ttl=60)
        result = await memory_backend.get("session1", "namespace1", "key1")
        assert result == "value1"

    @pytest.mark.asyncio
    async def test_get_nonexistent(self, memory_backend):
        """Test getting a non-existent key."""
        result = await memory_backend.get("session1", "namespace1", "nonexistent")
        assert result is None

    @pytest.mark.asyncio
    async def test_delete_existing(self, memory_backend):
        """Test deleting an existing key."""
        await memory_backend.set("session1", "namespace1", "key1", "value1", ttl=60)
        result = await memory_backend.delete("session1", "namespace1", "key1")
        assert result is True

        # Verify it's gone
        assert await memory_backend.get("session1", "namespace1", "key1") is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent(self, memory_backend):
        """Test deleting a non-existent key."""
        result = await memory_backend.delete("session1", "namespace1", "nonexistent")
        assert result is False

    @pytest.mark.asyncio
    async def test_update_existing(self, memory_backend):
        """Test updating an existing key."""
        await memory_backend.set("session1", "namespace1", "key1", "value1", ttl=60)
        await memory_backend.set("session1", "namespace1", "key1", "value2", ttl=60)
        result = await memory_backend.get("session1", "namespace1", "key1")
        assert result == "value2"


class TestFileMemoryTTL:
    """Tests for TTL functionality."""

    @pytest.mark.asyncio
    async def test_ttl_expiry(self, memory_backend):
        """Test that values expire after TTL."""
        # Set with very short TTL
        await memory_backend.set("session1", "namespace1", "key1", "value1", ttl=1)

        # Should exist immediately
        assert await memory_backend.get("session1", "namespace1", "key1") == "value1"

        # Wait for expiry
        await asyncio.sleep(2)

        # Should be expired
        result = await memory_backend.get("session1", "namespace1", "key1")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_ttl(self, memory_backend):
        """Test getting remaining TTL."""
        await memory_backend.set("session1", "namespace1", "key1", "value1", ttl=60)

        ttl = await memory_backend.get_ttl("session1", "namespace1", "key1")
        # Should be close to 60 seconds
        assert 55 <= ttl <= 60

    @pytest.mark.asyncio
    async def test_get_ttl_no_expiry(self, memory_backend):
        """Test getting TTL for key without expiry."""
        # Create backend with no default TTL
        backend = FileMemoryBackend(
            base_dir=memory_backend.base_dir,
            default_ttl=None
        )
        await backend.set("session1", "namespace1", "key1", "value1", ttl=None)

        ttl = await backend.get_ttl("session1", "namespace1", "key1")
        assert ttl == -1  # No TTL

    @pytest.mark.asyncio
    async def test_get_ttl_nonexistent(self, memory_backend):
        """Test getting TTL for non-existent key."""
        ttl = await memory_backend.get_ttl("session1", "namespace1", "nonexistent")
        assert ttl == -2  # Not found

    @pytest.mark.asyncio
    async def test_extend_ttl(self, memory_backend):
        """Test extending TTL."""
        await memory_backend.set("session1", "namespace1", "key1", "value1", ttl=60)

        # Extend by 60 seconds
        result = await memory_backend.extend_ttl("session1", "namespace1", "key1", 60)
        assert result is True

        # Check new TTL
        ttl = await memory_backend.get_ttl("session1", "namespace1", "key1")
        assert 115 <= ttl <= 120  # Should be around 120 seconds now

    @pytest.mark.asyncio
    async def test_extend_ttl_nonexistent(self, memory_backend):
        """Test extending TTL for non-existent key."""
        result = await memory_backend.extend_ttl("session1", "namespace1", "nonexistent", 60)
        assert result is False

    @pytest.mark.asyncio
    async def test_missing_ttl_raises_error(self, temp_memory_dir):
        """Test that missing TTL raises error when no default."""
        backend = FileMemoryBackend(
            base_dir=temp_memory_dir,
            default_ttl=None  # No default TTL
        )

        with pytest.raises(MissingTTLError):
            await backend.set("session1", "namespace1", "key1", "value1")

    @pytest.mark.asyncio
    async def test_default_ttl_used(self, temp_memory_dir):
        """Test that default TTL is used when not specified."""
        backend = FileMemoryBackend(
            base_dir=temp_memory_dir,
            default_ttl=3600
        )

        # Should not raise - uses default TTL
        await backend.set("session1", "namespace1", "key1", "value1")

        ttl = await backend.get_ttl("session1", "namespace1", "key1")
        assert ttl > 0


class TestFileMemorySize:
    """Tests for size limits."""

    @pytest.mark.asyncio
    async def test_size_limit_enforced(self, temp_memory_dir):
        """Test that size limit is enforced."""
        backend = FileMemoryBackend(
            base_dir=temp_memory_dir,
            default_ttl=3600,
            max_size=100  # Very small for testing
        )

        # This should exceed the limit
        large_value = "x" * 200

        with pytest.raises(MemorySizeExceededError):
            await backend.set("session1", "namespace1", "key1", large_value, ttl=60)

    @pytest.mark.asyncio
    async def test_size_limit_respected(self, temp_memory_dir):
        """Test that values under size limit work."""
        backend = FileMemoryBackend(
            base_dir=temp_memory_dir,
            default_ttl=3600,
            max_size=1000
        )

        # This should be under the limit
        value = "x" * 100

        # Should not raise
        await backend.set("session1", "namespace1", "key1", value, ttl=60)


class TestFileMemoryNamespaces:
    """Tests for namespace isolation."""

    @pytest.mark.asyncio
    async def test_namespace_isolation(self, memory_backend):
        """Test that namespaces are isolated."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=60)
        await memory_backend.set("session1", "ns2", "key1", "value2", ttl=60)

        assert await memory_backend.get("session1", "ns1", "key1") == "value1"
        assert await memory_backend.get("session1", "ns2", "key1") == "value2"

    @pytest.mark.asyncio
    async def test_session_isolation(self, memory_backend):
        """Test that sessions are isolated."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=60)
        await memory_backend.set("session2", "ns1", "key1", "value2", ttl=60)

        assert await memory_backend.get("session1", "ns1", "key1") == "value1"
        assert await memory_backend.get("session2", "ns1", "key1") == "value2"


class TestFileMemoryListKeys:
    """Tests for listing keys."""

    @pytest.mark.asyncio
    async def test_list_keys_all_namespaces(self, memory_backend):
        """Test listing keys across all namespaces."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=60)
        await memory_backend.set("session1", "ns1", "key2", "value2", ttl=60)
        await memory_backend.set("session1", "ns2", "key3", "value3", ttl=60)

        keys = await memory_backend.list_keys("session1")
        assert sorted(keys) == ["ns1:key1", "ns1:key2", "ns2:key3"]

    @pytest.mark.asyncio
    async def test_list_keys_filtered_namespace(self, memory_backend):
        """Test listing keys with namespace filter."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=60)
        await memory_backend.set("session1", "ns1", "key2", "value2", ttl=60)
        await memory_backend.set("session1", "ns2", "key3", "value3", ttl=60)

        keys = await memory_backend.list_keys("session1", namespace="ns1")
        assert sorted(keys) == ["key1", "key2"]

    @pytest.mark.asyncio
    async def test_list_keys_empty_session(self, memory_backend):
        """Test listing keys for empty session."""
        keys = await memory_backend.list_keys("empty_session")
        assert keys == []

    @pytest.mark.asyncio
    async def test_list_keys_expired_filtered(self, memory_backend):
        """Test that expired keys are filtered from list."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=1)
        await memory_backend.set("session1", "ns1", "key2", "value2", ttl=60)

        # Wait for first to expire
        await asyncio.sleep(2)

        keys = await memory_backend.list_keys("session1", namespace="ns1")
        assert keys == ["key2"]


class TestFileMemoryClearSession:
    """Tests for clearing sessions."""

    @pytest.mark.asyncio
    async def test_clear_session(self, memory_backend):
        """Test clearing all data for a session."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=60)
        await memory_backend.set("session1", "ns2", "key2", "value2", ttl=60)
        await memory_backend.set("session2", "ns1", "key3", "value3", ttl=60)

        count = await memory_backend.clear_session("session1")
        assert count == 2

        # Verify session1 data is gone
        assert await memory_backend.get("session1", "ns1", "key1") is None
        assert await memory_backend.get("session1", "ns2", "key2") is None

        # Verify session2 data remains
        assert await memory_backend.get("session2", "ns1", "key3") == "value3"

    @pytest.mark.asyncio
    async def test_clear_empty_session(self, memory_backend):
        """Test clearing an empty session."""
        count = await memory_backend.clear_session("empty_session")
        assert count == 0


class TestFileMemoryDataTypes:
    """Tests for different data types."""

    @pytest.mark.asyncio
    async def test_store_string(self, memory_backend):
        """Test storing strings."""
        await memory_backend.set("session1", "ns1", "key", "string value", ttl=60)
        assert await memory_backend.get("session1", "ns1", "key") == "string value"

    @pytest.mark.asyncio
    async def test_store_int(self, memory_backend):
        """Test storing integers."""
        await memory_backend.set("session1", "ns1", "key", 42, ttl=60)
        assert await memory_backend.get("session1", "ns1", "key") == 42

    @pytest.mark.asyncio
    async def test_store_float(self, memory_backend):
        """Test storing floats."""
        await memory_backend.set("session1", "ns1", "key", 3.14, ttl=60)
        assert await memory_backend.get("session1", "ns1", "key") == 3.14

    @pytest.mark.asyncio
    async def test_store_dict(self, memory_backend):
        """Test storing dictionaries."""
        data = {"nested": {"key": "value"}, "list": [1, 2, 3]}
        await memory_backend.set("session1", "ns1", "key", data, ttl=60)
        result = await memory_backend.get("session1", "ns1", "key")
        assert result == data

    @pytest.mark.asyncio
    async def test_store_list(self, memory_backend):
        """Test storing lists."""
        data = [1, 2, {"nested": "value"}]
        await memory_backend.set("session1", "ns1", "key", data, ttl=60)
        result = await memory_backend.get("session1", "ns1", "key")
        assert result == data

    @pytest.mark.asyncio
    async def test_store_none(self, memory_backend):
        """Test storing None."""
        await memory_backend.set("session1", "ns1", "key", None, ttl=60)
        assert await memory_backend.get("session1", "ns1", "key") is None


class TestFileMemoryCleanup:
    """Tests for cleanup functionality."""

    @pytest.mark.asyncio
    async def test_cleanup_expired(self, memory_backend):
        """Test cleaning up expired files."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=1)
        await memory_backend.set("session1", "ns1", "key2", "value2", ttl=60)

        # Wait for first to expire
        await asyncio.sleep(2)

        count = await memory_backend.cleanup_expired()
        assert count == 1

        # Verify file is gone
        assert await memory_backend.get("session1", "ns1", "key1") is None
        assert await memory_backend.get("session1", "ns1", "key2") == "value2"


class TestFileMemoryPathSanitization:
    """Tests for path component sanitization."""

    @pytest.mark.asyncio
    async def test_sanitize_path_separators(self, memory_backend):
        """Test that path separators are sanitized."""
        # These should not create subdirectories
        await memory_backend.set("session/1", "ns:1", "key|1", "value", ttl=60)
        result = await memory_backend.get("session/1", "ns:1", "key|1")
        assert result == "value"

    @pytest.mark.asyncio
    async def test_file_structure(self, temp_memory_dir):
        """Test that files are stored in correct structure."""
        backend = FileMemoryBackend(base_dir=temp_memory_dir)
        await backend.set("session1", "namespace1", "key1", "value1", ttl=60)

        expected_file = temp_memory_dir / "namespace1" / "session1" / "key1.json"
        assert expected_file.exists()

        # Verify JSON structure
        with open(expected_file) as f:
            data = json.load(f)
        assert data["value"] == "value1"
        assert data["namespace"] == "namespace1"
        assert data["session_id"] == "session1"
        assert data["key"] == "key1"
        assert "expires_at" in data
        assert "created_at" in data


class TestFileMemoryConcurrency:
    """Tests for concurrent access."""

    @pytest.mark.asyncio
    async def test_concurrent_reads(self, memory_backend):
        """Test concurrent reads."""
        await memory_backend.set("session1", "ns1", "key1", "value1", ttl=60)

        # Multiple concurrent reads
        results = await asyncio.gather(*[
            memory_backend.get("session1", "ns1", "key1")
            for _ in range(10)
        ])

        assert all(r == "value1" for r in results)

    @pytest.mark.asyncio
    async def test_concurrent_writes_same_key(self, memory_backend):
        """Test concurrent writes to the same key."""
        # Multiple concurrent writes - last one should win
        await asyncio.gather(*[
            memory_backend.set("session1", "ns1", "key1", f"value{i}", ttl=60)
            for i in range(5)
        ])

        # Should have one of the values
        result = await memory_backend.get("session1", "ns1", "key1")
        assert result in [f"value{i}" for i in range(5)]

    @pytest.mark.asyncio
    async def test_concurrent_writes_different_keys(self, memory_backend):
        """Test concurrent writes to different keys."""
        # Multiple concurrent writes to different keys
        await asyncio.gather(*[
            memory_backend.set("session1", "ns1", f"key{i}", f"value{i}", ttl=60)
            for i in range(10)
        ])

        # All should be present
        for i in range(10):
            result = await memory_backend.get("session1", "ns1", f"key{i}")
            assert result == f"value{i}"

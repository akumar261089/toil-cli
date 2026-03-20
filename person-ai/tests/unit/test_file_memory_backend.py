"""Tests for file-based memory backend.

Tests the FileMemoryBackend class which provides file-based storage
for local development mode.
"""

import asyncio
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_os.memory.file_backend import FileMemoryBackend
from ai_os.core.exceptions import MissingTTLError, MemorySizeExceededError


@pytest.fixture
async def file_backend():
    """Create a file backend in a temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        backend = FileMemoryBackend(
            base_dir=Path(tmpdir),
            default_ttl=3600,
            max_size=1024 * 1024  # 1MB for testing
        )
        yield backend


@pytest.fixture
async def no_ttl_backend():
    """Create a file backend with no default TTL."""
    with tempfile.TemporaryDirectory() as tmpdir:
        backend = FileMemoryBackend(
            base_dir=Path(tmpdir),
            default_ttl=None,
            max_size=1024 * 1024
        )
        yield backend


class TestFileMemoryBasicOperations:
    """Tests for basic CRUD operations."""

    async def test_set_and_get(self, file_backend):
        """Test setting and getting a value."""
        await file_backend.set("session1", "ns1", "key1", "value1", ttl=3600)
        result = await file_backend.get("session1", "ns1", "key1")
        assert result == "value1"

    async def test_get_nonexistent(self, file_backend):
        """Test getting a non-existent key."""
        result = await file_backend.get("session1", "ns1", "nonexistent")
        assert result is None

    async def test_delete_existing(self, file_backend):
        """Test deleting an existing key."""
        await file_backend.set("session1", "ns1", "key1", "value1", ttl=3600)
        result = await file_backend.delete("session1", "ns1", "key1")
        assert result is True
        assert await file_backend.get("session1", "ns1", "key1") is None

    async def test_delete_nonexistent(self, file_backend):
        """Test deleting a non-existent key."""
        result = await file_backend.delete("session1", "ns1", "nonexistent")
        assert result is False

    async def test_update_existing(self, file_backend):
        """Test updating an existing key."""
        await file_backend.set("session1", "ns1", "key1", "value1", ttl=3600)
        await file_backend.set("session1", "ns1", "key1", "value2", ttl=3600)
        result = await file_backend.get("session1", "ns1", "key1")
        assert result == "value2"


class TestFileMemoryDataTypes:
    """Tests for storing different data types."""

    async def test_store_string(self, file_backend):
        """Test storing a string."""
        await file_backend.set("s", "ns", "key", "hello", ttl=3600)
        assert await file_backend.get("s", "ns", "key") == "hello"

    async def test_store_int(self, file_backend):
        """Test storing an integer."""
        await file_backend.set("s", "ns", "key", 42, ttl=3600)
        assert await file_backend.get("s", "ns", "key") == 42

    async def test_store_float(self, file_backend):
        """Test storing a float."""
        await file_backend.set("s", "ns", "key", 3.14, ttl=3600)
        assert await file_backend.get("s", "ns", "key") == 3.14

    async def test_store_dict(self, file_backend):
        """Test storing a dictionary."""
        data = {"name": "test", "value": 123}
        await file_backend.set("s", "ns", "key", data, ttl=3600)
        result = await file_backend.get("s", "ns", "key")
        assert result == data

    async def test_store_list(self, file_backend):
        """Test storing a list."""
        data = [1, 2, 3, "four"]
        await file_backend.set("s", "ns", "key", data, ttl=3600)
        result = await file_backend.get("s", "ns", "key")
        assert result == data

    async def test_store_none(self, file_backend):
        """Test storing None."""
        await file_backend.set("s", "ns", "key", None, ttl=3600)
        assert await file_backend.get("s", "ns", "key") is None

    async def test_store_nested(self, file_backend):
        """Test storing nested structures."""
        data = {
            "level1": {
                "level2": {
                    "level3": ["value"]
                }
            }
        }
        await file_backend.set("s", "ns", "key", data, ttl=3600)
        result = await file_backend.get("s", "ns", "key")
        assert result == data


class TestFileMemoryTTL:
    """Tests for TTL functionality."""

    async def test_ttl_required_by_default(self, file_backend):
        """Test that TTL is required by default."""
        with pytest.raises(MissingTTLError):
            await file_backend.set("s", "ns", "key", "value")

    async def test_custom_ttl(self, file_backend):
        """Test setting a custom TTL."""
        await file_backend.set("s", "ns", "key", "value", ttl=7200)
        ttl_remaining = await file_backend.get_ttl("s", "ns", "key")
        # Should be close to 7200, allowing for test execution time
        assert 7100 < ttl_remaining <= 7200

    async def test_expired_value_returns_none(self, file_backend):
        """Test that expired values return None."""
        # Set with very short TTL
        await file_backend.set("s", "ns", "key", "value", ttl=1)

        # Wait for expiry
        await asyncio.sleep(2)

        # Should return None
        result = await file_backend.get("s", "ns", "key")
        assert result is None

    async def test_get_ttl_nonexistent(self, file_backend):
        """Test getting TTL for non-existent key."""
        ttl = await file_backend.get_ttl("s", "ns", "nonexistent")
        assert ttl == -2

    async def test_extend_ttl(self, file_backend):
        """Test extending TTL."""
        await file_backend.set("s", "ns", "key", "value", ttl=3600)

        # Extend by 1 hour
        result = await file_backend.extend_ttl("s", "ns", "key", 3600)
        assert result is True

        # TTL should now be close to 2 hours
        ttl = await file_backend.get_ttl("s", "ns", "key")
        assert 7100 < ttl <= 7200

    async def test_extend_ttl_nonexistent(self, file_backend):
        """Test extending TTL for non-existent key."""
        result = await file_backend.extend_ttl("s", "ns", "nonexistent", 3600)
        assert result is False

    async def test_no_ttl_returns_negative_one(self, no_ttl_backend):
        """Test that no TTL returns -1."""
        # This backend has no default TTL, so we need to explicitly pass None
        await no_ttl_backend.set("s", "ns", "key", "value", ttl=None)
        ttl = await no_ttl_backend.get_ttl("s", "ns", "key")
        assert ttl == -1


class TestFileMemorySessionIsolation:
    """Tests for session isolation."""

    async def test_session_isolation(self, file_backend):
        """Test that different sessions are isolated."""
        await file_backend.set("session1", "ns", "key", "value1", ttl=3600)
        await file_backend.set("session2", "ns", "key", "value2", ttl=3600)

        assert await file_backend.get("session1", "ns", "key") == "value1"
        assert await file_backend.get("session2", "ns", "key") == "value2"

    async def test_namespace_isolation(self, file_backend):
        """Test that different namespaces are isolated."""
        await file_backend.set("session", "ns1", "key", "value1", ttl=3600)
        await file_backend.set("session", "ns2", "key", "value2", ttl=3600)

        assert await file_backend.get("session", "ns1", "key") == "value1"
        assert await file_backend.get("session", "ns2", "key") == "value2"

    async def test_clear_session(self, file_backend):
        """Test clearing all data for a session."""
        await file_backend.set("session1", "ns1", "key1", "value1", ttl=3600)
        await file_backend.set("session1", "ns2", "key2", "value2", ttl=3600)
        await file_backend.set("session2", "ns1", "key1", "value3", ttl=3600)

        count = await file_backend.clear_session("session1")
        assert count == 2

        assert await file_backend.get("session1", "ns1", "key1") is None
        assert await file_backend.get("session1", "ns2", "key2") is None
        assert await file_backend.get("session2", "ns1", "key1") == "value3"


class TestFileMemoryListKeys:
    """Tests for listing keys."""

    async def test_list_keys_all_namespaces(self, file_backend):
        """Test listing keys across all namespaces."""
        await file_backend.set("session", "ns1", "key1", "value1", ttl=3600)
        await file_backend.set("session", "ns2", "key2", "value2", ttl=3600)

        keys = await file_backend.list_keys("session")
        assert sorted(keys) == ["ns1:key1", "ns2:key2"]

    async def test_list_keys_filtered_namespace(self, file_backend):
        """Test listing keys with namespace filter."""
        await file_backend.set("session", "ns1", "key1", "value1", ttl=3600)
        await file_backend.set("session", "ns1", "key2", "value2", ttl=3600)
        await file_backend.set("session", "ns2", "key3", "value3", ttl=3600)

        keys = await file_backend.list_keys("session", namespace="ns1")
        assert sorted(keys) == ["key1", "key2"]

    async def test_list_keys_empty_session(self, file_backend):
        """Test listing keys for empty session."""
        keys = await file_backend.list_keys("empty_session")
        assert keys == []

    async def test_list_keys_expired_filtered(self, file_backend):
        """Test that expired keys are filtered from list."""
        await file_backend.set("session", "ns", "key1", "value1", ttl=1)
        await file_backend.set("session", "ns", "key2", "value2", ttl=3600)

        await asyncio.sleep(2)

        keys = await file_backend.list_keys("session", namespace="ns")
        assert keys == ["key2"]


class TestFileMemorySizeLimits:
    """Tests for size limit enforcement."""

    async def test_size_limit_enforced(self):
        """Test that size limit is enforced."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backend = FileMemoryBackend(
                base_dir=Path(tmpdir),
                default_ttl=3600,
                max_size=100  # Very small for testing
            )

            with pytest.raises(MemorySizeExceededError):
                await backend.set("s", "ns", "key", "x" * 200, ttl=3600)

    async def test_size_limit_respected(self):
        """Test that values under limit are accepted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backend = FileMemoryBackend(
                base_dir=Path(tmpdir),
                default_ttl=3600,
                max_size=1000
            )

            # Should not raise
            await backend.set("s", "ns", "key", "small value", ttl=3600)
            assert await backend.get("s", "ns", "key") == "small value"


class TestFileMemoryPathSanitization:
    """Tests for path component sanitization."""

    async def test_special_chars_in_namespace(self, file_backend):
        """Test handling special characters in namespace."""
        await file_backend.set("session", "ns/with/slashes", "key", "value", ttl=3600)
        assert await file_backend.get("session", "ns/with/slashes", "key") == "value"

    async def test_special_chars_in_key(self, file_backend):
        """Test handling special characters in key."""
        await file_backend.set("session", "ns", "key:with:colons", "value", ttl=3600)
        assert await file_backend.get("session", "ns", "key:with:colons") == "value"

    async def test_unicode_in_components(self, file_backend):
        """Test handling unicode in namespace and key."""
        await file_backend.set("session", "nämespace", "këy", "välüe", ttl=3600)
        assert await file_backend.get("session", "nämespace", "këy") == "välüe"


class TestFileMemoryStorageFormat:
    """Tests for the underlying storage format."""

    async def test_file_format(self, file_backend):
        """Test that files are stored in expected format."""
        await file_backend.set("session1", "ns1", "key1", {"data": "value"}, ttl=3600)

        file_path = file_backend._get_file_path("session1", "ns1", "key1")
        assert file_path.exists()

        with open(file_path, 'r') as f:
            data = json.load(f)

        assert data["value"] == {"data": "value"}
        assert data["namespace"] == "ns1"
        assert data["session_id"] == "session1"
        assert data["key"] == "key1"
        assert "expires_at" in data
        assert "created_at" in data

    async def test_directory_structure(self, file_backend):
        """Test that directory structure is created correctly."""
        await file_backend.set("session1", "ns1", "key1", "value", ttl=3600)

        expected_dir = file_backend.base_dir / "ns1" / "session1"
        assert expected_dir.exists()
        assert (expected_dir / "key1.json").exists()


class TestFileMemoryCleanup:
    """Tests for cleanup functionality."""

    async def test_cleanup_expired(self, file_backend):
        """Test cleaning up expired files."""
        await file_backend.set("s", "ns", "key1", "value1", ttl=1)
        await file_backend.set("s", "ns", "key2", "value2", ttl=3600)

        await asyncio.sleep(2)

        count = await file_backend.cleanup_expired()
        assert count == 1

        assert await file_backend.get("s", "ns", "key1") is None
        assert await file_backend.get("s", "ns", "key2") == "value2"

    async def test_empty_directories_removed_on_delete(self, file_backend):
        """Test that empty directories are removed on delete."""
        await file_backend.set("s", "ns", "key", "value", ttl=3600)

        session_dir = file_backend.base_dir / "ns" / "s"
        assert session_dir.exists()

        await file_backend.delete("s", "ns", "key")

        # Session directory should be removed
        assert not session_dir.exists()

        # Namespace directory might also be removed if empty
        ns_dir = file_backend.base_dir / "ns"
        # This depends on timing, so we just check no error is raised

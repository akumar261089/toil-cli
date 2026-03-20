"""File-based memory backend for local development.

Provides file-based storage using JSON files on disk.
Supports TTL via file modification times and uses file locking for thread safety.

Storage layout:
    {data_dir}/memory/{namespace}/{session_id}/{key}.json

Each JSON file contains:
    {
        "value": <serialized value>,
        "expires_at": <ISO timestamp or null>,
        "created_at": <ISO timestamp>,
        "namespace": <namespace>,
        "session_id": <session_id>,
        "key": <key>
    }
"""

import asyncio
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import structlog
from filelock import FileLock, Timeout

from ai_os.core.exceptions import MissingTTLError, MemorySizeExceededError
from ai_os.observability.metrics import MEMORY_OPERATIONS, MEMORY_LATENCY, timed

logger = structlog.get_logger()

# Maximum size for a single value (2MB)
MAX_VALUE_SIZE = 2 * 1024 * 1024

# Lock timeout for file operations
LOCK_TIMEOUT = 5  # seconds


class FileMemoryBackend:
    """File-based memory backend for local development.

    Provides memory storage using JSON files on disk with TTL support
    via file modification times. Uses file locking for thread safety.

    Attributes:
        base_dir: Base directory for memory storage
        default_ttl: Default TTL in seconds for keys
        max_size: Maximum size for a single value
    """

    def __init__(
        self,
        base_dir: Path,
        default_ttl: int = 3600,  # 1 hour default
        max_size: int = MAX_VALUE_SIZE
    ):
        """Initialize file-based memory backend.

        Args:
            base_dir: Base directory for memory storage
            default_ttl: Default TTL in seconds
            max_size: Maximum size for a single value
        """
        self.base_dir = Path(base_dir)
        self.default_ttl = default_ttl
        self.max_size = max_size
        self._lock = asyncio.Lock()  # Async lock for coroutine safety

        # Ensure base directory exists
        self.base_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "File memory backend initialized",
            base_dir=str(base_dir),
            default_ttl=default_ttl
        )

    def _get_file_path(self, session_id: str, namespace: str, key: str) -> Path:
        """Get the file path for a key.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The actual key

        Returns:
            Path to the JSON file
        """
        # Sanitize components for filesystem safety
        safe_namespace = self._sanitize_path_component(namespace)
        safe_session = self._sanitize_path_component(session_id)
        safe_key = self._sanitize_path_component(key)

        dir_path = self.base_dir / safe_namespace / safe_session
        return dir_path / f"{safe_key}.json"

    def _sanitize_path_component(self, component: str) -> str:
        """Sanitize a string for use as a path component.

        Replaces characters that are unsafe for filesystem paths.

        Args:
            component: String to sanitize

        Returns:
            Sanitized string safe for use in paths
        """
        # Replace path separators and other unsafe characters
        unsafe = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        result = component
        for char in unsafe:
            result = result.replace(char, '_')
        return result

    def _is_expired(self, file_path: Path) -> bool:
        """Check if a file has expired based on its content or mtime.

        Args:
            file_path: Path to the JSON file

        Returns:
            True if expired, False otherwise
        """
        if not file_path.exists():
            return True

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            expires_at = data.get('expires_at')
            if expires_at is None:
                return False

            expiry = datetime.fromisoformat(expires_at)
            return datetime.utcnow() > expiry

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning("Failed to parse memory file for expiry check", path=str(file_path), error=str(e))
            # If we can't read it, consider it expired
            return True

    def _cleanup_expired(self, file_path: Path) -> None:
        """Remove expired file if it exists.

        Args:
            file_path: Path to check and cleanup
        """
        if file_path.exists() and self._is_expired(file_path):
            try:
                file_path.unlink()
                # Clean up empty parent directories
                parent = file_path.parent
                while parent != self.base_dir:
                    try:
                        parent.rmdir()  # Only removes if empty
                        parent = parent.parent
                    except OSError:
                        break
                logger.debug("Cleaned up expired memory file", path=str(file_path))
            except OSError as e:
                logger.warning("Failed to cleanup expired file", path=str(file_path), error=str(e))

    @timed(MEMORY_LATENCY, labels={"tier": "file", "operation": "get"})
    async def get(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> Optional[Any]:
        """Get a value from file-based memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to retrieve

        Returns:
            The stored value or None if not found or expired
        """
        file_path = self._get_file_path(session_id, namespace, key)

        async with self._lock:
            if not file_path.exists():
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="get",
                    result="miss"
                ).inc()
                return None

            # Check if expired
            if self._is_expired(file_path):
                self._cleanup_expired(file_path)
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="get",
                    result="expired"
                ).inc()
                return None

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="get",
                    result="hit"
                ).inc()

                return data.get('value')

            except (json.JSONDecodeError, OSError) as e:
                logger.error("Failed to read memory file", path=str(file_path), error=str(e))
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="get",
                    result="error"
                ).inc()
                return None

    @timed(MEMORY_LATENCY, labels={"tier": "file", "operation": "set"})
    async def set(
        self,
        session_id: str,
        namespace: str,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> None:
        """Set a value in file-based memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to set
            value: The value to store
            ttl: Optional TTL in seconds (required by default)

        Raises:
            MissingTTLError: If TTL is not provided and no default exists
            MemorySizeExceededError: If value exceeds size limit
        """
        # Enforce TTL requirement
        effective_ttl = ttl or self.default_ttl
        if effective_ttl is None:
            raise MissingTTLError(f"{namespace}:{key}")

        # Check size limit
        serialized_value = json.dumps(value)
        size = len(serialized_value.encode('utf-8'))

        if size > self.max_size:
            raise MemorySizeExceededError(
                key=f"{namespace}:{key}",
                size=size,
                limit=self.max_size
            )

        file_path = self._get_file_path(session_id, namespace, key)
        expires_at = datetime.utcnow() + timedelta(seconds=effective_ttl)

        data = {
            "value": value,
            "expires_at": expires_at.isoformat(),
            "created_at": datetime.utcnow().isoformat(),
            "namespace": namespace,
            "session_id": session_id,
            "key": key
        }

        async with self._lock:
            try:
                # Ensure parent directory exists
                file_path.parent.mkdir(parents=True, exist_ok=True)

                # Use file lock for thread safety
                lock_path = file_path.with_suffix('.lock')
                with FileLock(lock_path, timeout=LOCK_TIMEOUT):
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2)

                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="set",
                    result="success"
                ).inc()

                logger.debug(
                    "File memory value set",
                    session_id=session_id,
                    namespace=namespace,
                    key=key,
                    ttl=effective_ttl,
                    path=str(file_path)
                )

            except Timeout:
                logger.error("Failed to acquire lock for memory file", path=str(file_path))
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="set",
                    result="error"
                ).inc()
                raise
            except OSError as e:
                logger.error("Failed to write memory file", path=str(file_path), error=str(e))
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="set",
                    result="error"
                ).inc()
                raise

    @timed(MEMORY_LATENCY, labels={"tier": "file", "operation": "delete"})
    async def delete(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> bool:
        """Delete a value from file-based memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to delete

        Returns:
            True if key existed and was deleted
        """
        file_path = self._get_file_path(session_id, namespace, key)

        async with self._lock:
            if not file_path.exists():
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="delete",
                    result="not_found"
                ).inc()
                return False

            try:
                # Use file lock for thread safety
                lock_path = file_path.with_suffix('.lock')
                with FileLock(lock_path, timeout=LOCK_TIMEOUT):
                    file_path.unlink()

                # Clean up empty parent directories
                parent = file_path.parent
                while parent != self.base_dir:
                    try:
                        parent.rmdir()
                        parent = parent.parent
                    except OSError:
                        break

                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="delete",
                    result="success"
                ).inc()

                return True

            except Timeout:
                logger.error("Failed to acquire lock for delete", path=str(file_path))
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="delete",
                    result="error"
                ).inc()
                return False
            except OSError as e:
                logger.error("Failed to delete memory file", path=str(file_path), error=str(e))
                MEMORY_OPERATIONS.labels(
                    tier="file",
                    operation="delete",
                    result="error"
                ).inc()
                return False

    @timed(MEMORY_LATENCY, labels={"tier": "file", "operation": "list"})
    async def list_keys(
        self,
        session_id: str,
        namespace: Optional[str] = None
    ) -> list[str]:
        """List keys in file-based memory.

        Args:
            session_id: Session ID for isolation
            namespace: Optional namespace filter

        Returns:
            List of keys (format: "namespace:key" or just "key" if namespace specified)
        """
        keys = []

        async with self._lock:
            if namespace:
                # List keys in specific namespace
                namespace_dir = self.base_dir / self._sanitize_path_component(namespace)
                session_dir = namespace_dir / self._sanitize_path_component(session_id)

                if session_dir.exists():
                    for file_path in session_dir.glob('*.json'):
                        if file_path.suffix == '.json' and not file_path.name.endswith('.lock'):
                            # Check if expired
                            if self._is_expired(file_path):
                                self._cleanup_expired(file_path)
                                continue

                            key = file_path.stem
                            keys.append(key)
            else:
                # List keys across all namespaces
                for ns_dir in self.base_dir.iterdir():
                    if not ns_dir.is_dir():
                        continue

                    session_dir = ns_dir / self._sanitize_path_component(session_id)
                    if not session_dir.exists():
                        continue

                    ns_name = ns_dir.name
                    for file_path in session_dir.glob('*.json'):
                        if file_path.suffix == '.json' and not file_path.name.endswith('.lock'):
                            # Check if expired
                            if self._is_expired(file_path):
                                self._cleanup_expired(file_path)
                                continue

                            key = file_path.stem
                            keys.append(f"{ns_name}:{key}")

        return sorted(keys)

    async def clear_session(self, session_id: str) -> int:
        """Clear all data for a session.

        Args:
            session_id: Session ID to clear

        Returns:
            Number of keys deleted
        """
        count = 0

        async with self._lock:
            for ns_dir in self.base_dir.iterdir():
                if not ns_dir.is_dir():
                    continue

                session_dir = ns_dir / self._sanitize_path_component(session_id)
                if not session_dir.exists():
                    continue

                try:
                    for file_path in session_dir.glob('*.json'):
                        if file_path.suffix == '.json':
                            try:
                                file_path.unlink()
                                count += 1
                            except OSError:
                                pass

                    # Remove empty session directory
                    try:
                        session_dir.rmdir()
                    except OSError:
                        pass

                except OSError as e:
                    logger.warning("Error clearing session", session_id=session_id, error=str(e))

        logger.info("Cleared session from file memory", session_id=session_id, keys_deleted=count)
        return count

    async def get_ttl(self, session_id: str, namespace: str, key: str) -> int:
        """Get remaining TTL for a key.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to check

        Returns:
            Remaining TTL in seconds, -1 if no TTL, -2 if not found
        """
        file_path = self._get_file_path(session_id, namespace, key)

        async with self._lock:
            if not file_path.exists():
                return -2

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                expires_at_str = data.get('expires_at')
                if expires_at_str is None:
                    return -1

                expires_at = datetime.fromisoformat(expires_at_str)
                remaining = int((expires_at - datetime.utcnow()).total_seconds())

                return max(0, remaining)

            except (json.JSONDecodeError, KeyError, ValueError) as e:
                logger.warning("Failed to read TTL", path=str(file_path), error=str(e))
                return -2

    async def extend_ttl(
        self,
        session_id: str,
        namespace: str,
        key: str,
        additional_seconds: int
    ) -> bool:
        """Extend TTL for a key.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to extend
            additional_seconds: Seconds to add

        Returns:
            True if key exists and TTL was extended
        """
        file_path = self._get_file_path(session_id, namespace, key)

        async with self._lock:
            if not file_path.exists():
                return False

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                expires_at_str = data.get('expires_at')
                if expires_at_str is None:
                    return False

                current_expiry = datetime.fromisoformat(expires_at_str)
                new_expiry = current_expiry + timedelta(seconds=additional_seconds)
                data['expires_at'] = new_expiry.isoformat()

                # Use file lock for thread safety
                lock_path = file_path.with_suffix('.lock')
                with FileLock(lock_path, timeout=LOCK_TIMEOUT):
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2)

                return True

            except (json.JSONDecodeError, Timeout, OSError) as e:
                logger.warning("Failed to extend TTL", path=str(file_path), error=str(e))
                return False

    async def cleanup_expired(self) -> int:
        """Clean up all expired files.

        Returns:
            Number of files cleaned up
        """
        count = 0

        async with self._lock:
            for ns_dir in self.base_dir.rglob('*'):
                if ns_dir.is_file() and ns_dir.suffix == '.json':
                    if self._is_expired(ns_dir):
                        self._cleanup_expired(ns_dir)
                        count += 1

        logger.info("Cleaned up expired memory files", count=count)
        return count

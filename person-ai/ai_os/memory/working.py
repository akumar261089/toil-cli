"""Tier 1 Memory - Redis-based working memory.

Provides fast, ephemeral memory storage with TTL support.
All operations are namespaced by session for isolation.
"""

import json
from typing import Any, Optional
from datetime import datetime

import redis.asyncio as redis
import structlog

from ai_os.core.exceptions import MissingTTLError, MemorySizeExceededError, MemoryIsolationError
from ai_os.core.context import get_current_context
from ai_os.observability.metrics import (
    MEMORY_OPERATIONS,
    MEMORY_LATENCY,
    MEMORY_SIZE,
    timed
)

logger = structlog.get_logger()

# Maximum size for a single value (2MB)
MAX_VALUE_SIZE = 2 * 1024 * 1024


class Tier1Memory:
    """Redis-based working memory.

    Provides fast, ephemeral storage with automatic TTL enforcement.
    All keys are automatically namespaced by session ID for isolation.

    Attributes:
        redis_client: The Redis client instance
        default_ttl: Default TTL in seconds for keys
    """

    def __init__(
        self,
        redis_client: redis.Redis,
        default_ttl: int = 3600  # 1 hour default
    ):
        """Initialize Tier 1 memory.

        Args:
            redis_client: Configured Redis client
            default_ttl: Default TTL in seconds
        """
        self.redis = redis_client
        self.default_ttl = default_ttl

    def _make_key(self, session_id: str, namespace: str, key: str) -> str:
        """Create a fully qualified Redis key.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The actual key

        Returns:
            Fully qualified key like "ai_os:session:{session_id}:{namespace}:{key}"
        """
        return f"ai_os:session:{session_id}:{namespace}:{key}"

    def _parse_key(self, redis_key: str) -> tuple[str, str, str]:
        """Parse a Redis key into components.

        Args:
            redis_key: The full Redis key

        Returns:
            Tuple of (session_id, namespace, key)
        """
        parts = redis_key.split(":")
        if len(parts) >= 5:
            return parts[3], parts[4], ":".join(parts[5:])
        return "", "", redis_key

    @timed(MEMORY_LATENCY, labels={"tier": "working", "operation": "get"})
    async def get(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> Optional[Any]:
        """Get a value from working memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to retrieve

        Returns:
            The stored value or None if not found
        """
        full_key = self._make_key(session_id, namespace, key)

        try:
            data = await self.redis.get(full_key)

            if data is None:
                MEMORY_OPERATIONS.labels(
                    tier="working",
                    operation="get",
                    result="miss"
                ).inc()
                return None

            MEMORY_OPERATIONS.labels(
                tier="working",
                operation="get",
                result="hit"
            ).inc()

            return json.loads(data)

        except Exception as e:
            logger.error("Tier 1 get failed", key=full_key, error=str(e))
            MEMORY_OPERATIONS.labels(
                tier="working",
                operation="get",
                result="error"
            ).inc()
            raise

    @timed(MEMORY_LATENCY, labels={"tier": "working", "operation": "set"})
    async def set(
        self,
        session_id: str,
        namespace: str,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> None:
        """Set a value in working memory.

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
        serialized = json.dumps(value)
        size = len(serialized.encode('utf-8'))

        if size > MAX_VALUE_SIZE:
            raise MemorySizeExceededError(
                key=f"{namespace}:{key}",
                size=size,
                limit=MAX_VALUE_SIZE
            )

        full_key = self._make_key(session_id, namespace, key)

        try:
            await self.redis.setex(full_key, effective_ttl, serialized)

            MEMORY_OPERATIONS.labels(
                tier="working",
                operation="set",
                result="success"
            ).inc()

            # Update size gauge
            MEMORY_SIZE.labels(
                tier="working",
                session_id=session_id
            ).set(size)

            logger.debug(
                "Tier 1 value set",
                session_id=session_id,
                namespace=namespace,
                key=key,
                ttl=effective_ttl
            )

        except Exception as e:
            logger.error("Tier 1 set failed", key=full_key, error=str(e))
            MEMORY_OPERATIONS.labels(
                tier="working",
                operation="set",
                result="error"
            ).inc()
            raise

    @timed(MEMORY_LATENCY, labels={"tier": "working", "operation": "delete"})
    async def delete(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> bool:
        """Delete a value from working memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to delete

        Returns:
            True if key existed and was deleted
        """
        full_key = self._make_key(session_id, namespace, key)

        try:
            result = await self.redis.delete(full_key)

            MEMORY_OPERATIONS.labels(
                tier="working",
                operation="delete",
                result="success" if result > 0 else "not_found"
            ).inc()

            return result > 0

        except Exception as e:
            logger.error("Tier 1 delete failed", key=full_key, error=str(e))
            MEMORY_OPERATIONS.labels(
                tier="working",
                operation="delete",
                result="error"
            ).inc()
            raise

    @timed(MEMORY_LATENCY, labels={"tier": "working", "operation": "list"})
    async def list_keys(
        self,
        session_id: str,
        namespace: Optional[str] = None
    ) -> list[str]:
        """List keys in working memory.

        Args:
            session_id: Session ID for isolation
            namespace: Optional namespace filter

        Returns:
            List of keys (without session prefix)
        """
        pattern = f"ai_os:session:{session_id}:"
        if namespace:
            pattern += f"{namespace}:*"
        else:
            pattern += "*"

        try:
            keys = await self.redis.keys(pattern)

            # Parse keys to return just the key part
            result = []
            for key in keys:
                key_str = key.decode('utf-8') if isinstance(key, bytes) else key
                _, ns, k = self._parse_key(key_str)
                if namespace and ns != namespace:
                    continue
                result.append(f"{ns}:{k}" if not namespace else k)

            return result

        except Exception as e:
            logger.error("Tier 1 list_keys failed", pattern=pattern, error=str(e))
            raise

    async def clear_session(self, session_id: str) -> int:
        """Clear all data for a session.

        Args:
            session_id: Session ID to clear

        Returns:
            Number of keys deleted
        """
        pattern = f"ai_os:session:{session_id}:*"

        try:
            keys = await self.redis.keys(pattern)
            if keys:
                count = await self.redis.delete(*keys)
                logger.info("Cleared session from Tier 1", session_id=session_id, keys_deleted=count)
                return count
            return 0

        except Exception as e:
            logger.error("Tier 1 clear_session failed", session_id=session_id, error=str(e))
            raise

    async def get_ttl(self, session_id: str, namespace: str, key: str) -> int:
        """Get remaining TTL for a key.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to check

        Returns:
            Remaining TTL in seconds, -1 if no TTL, -2 if not found
        """
        full_key = self._make_key(session_id, namespace, key)
        return await self.redis.ttl(full_key)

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
        full_key = self._make_key(session_id, namespace, key)

        current_ttl = await self.redis.ttl(full_key)
        if current_ttl > 0:
            new_ttl = current_ttl + additional_seconds
            return await self.redis.expire(full_key, new_ttl)
        return False

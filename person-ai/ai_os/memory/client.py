"""Memory client abstract base class.

Defines the interface that all memory backends must implement.
This ensures that Tier1Memory (Redis) and FileMemoryBackend (File)
provide the same interface.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional


class MemoryClient(ABC):
    """Abstract base class for memory clients.

    All memory backends (Redis, File, etc.) must implement this interface
to ensure consistent behavior across different storage implementations.
    """

    @abstractmethod
    async def get(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> Optional[Any]:
        """Get a value from memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to retrieve

        Returns:
            The stored value or None if not found
        """
        pass

    @abstractmethod
    async def set(
        self,
        session_id: str,
        namespace: str,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> None:
        """Set a value in memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to set
            value: The value to store
            ttl: Optional TTL in seconds
        """
        pass

    @abstractmethod
    async def delete(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> bool:
        """Delete a value from memory.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to delete

        Returns:
            True if key existed and was deleted
        """
        pass

    @abstractmethod
    async def list_keys(
        self,
        session_id: str,
        namespace: Optional[str] = None
    ) -> list[str]:
        """List keys in memory.

        Args:
            session_id: Session ID for isolation
            namespace: Optional namespace filter

        Returns:
            List of keys
        """
        pass

    @abstractmethod
    async def clear_session(self, session_id: str) -> int:
        """Clear all data for a session.

        Args:
            session_id: Session ID to clear

        Returns:
            Number of keys deleted
        """
        pass

    @abstractmethod
    async def get_ttl(self, session_id: str, namespace: str, key: str) -> int:
        """Get remaining TTL for a key.

        Args:
            session_id: Session ID for isolation
            namespace: Key namespace
            key: The key to check

        Returns:
            Remaining TTL in seconds, -1 if no TTL, -2 if not found
        """
        pass

    @abstractmethod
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
        pass

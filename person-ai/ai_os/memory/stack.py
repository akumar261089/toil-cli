"""Memory Stack - Unified interface for Tier 1 and Tier 2 memory.

Provides a unified interface that automatically manages data between
fast ephemeral (Tier 1) and persistent (Tier 2) storage.
"""

from enum import Enum
from typing import Any, Optional

import structlog

from ai_os.memory.working import Tier1Memory
from ai_os.memory.session import Tier2Memory
from ai_os.core.exceptions import TierNotAvailableError

logger = structlog.get_logger()


class MemoryTier(Enum):
    """Memory tier options."""
    TIER_1 = "tier1"  # Redis - fast, ephemeral
    TIER_2 = "tier2"  # PostgreSQL - persistent
    AUTO = "auto"     # Automatic selection


class MemoryStack:
    """Unified memory interface.

    Provides a single interface for memory operations that automatically
    manages data between Tier 1 (Redis) and Tier 2 (PostgreSQL) storage.

    Attributes:
        tier1: Tier 1 memory instance (Redis)
        tier2: Tier 2 memory instance (PostgreSQL)
    """

    def __init__(
        self,
        tier1: Optional[Tier1Memory] = None,
        tier2: Optional[Tier2Memory] = None
    ):
        """Initialize memory stack.

        Args:
            tier1: Tier 1 memory instance
            tier2: Tier 2 memory instance
        """
        self.tier1 = tier1
        self.tier2 = tier2

        if not self.tier1 and not self.tier2:
            logger.warning("Memory stack initialized with no tiers")

    async def get(
        self,
        session_id: str,
        namespace: str,
        key: str,
        tier: MemoryTier = MemoryTier.AUTO
    ) -> Optional[Any]:
        """Get a value from memory.

        Tries Tier 1 first, then falls back to Tier 2.

        Args:
            session_id: Session ID
            namespace: Key namespace
            key: The key
            tier: Which tier to use (default: AUTO)

        Returns:
            The stored value or None
        """
        if tier == MemoryTier.TIER_1 or tier == MemoryTier.AUTO:
            if self.tier1:
                try:
                    value = await self.tier1.get(session_id, namespace, key)
                    if value is not None:
                        logger.debug(
                            "Memory hit on Tier 1",
                            session_id=session_id,
                            namespace=namespace,
                            key=key
                        )
                        return value
                except Exception as e:
                    logger.warning("Tier 1 get failed, trying Tier 2", error=str(e))

        if tier == MemoryTier.TIER_2 or tier == MemoryTier.AUTO:
            if self.tier2:
                try:
                    value = await self.tier2.get(session_id, namespace, key)
                    if value is not None:
                        logger.debug(
                            "Memory hit on Tier 2",
                            session_id=session_id,
                            namespace=namespace,
                            key=key
                        )
                        # Promote to Tier 1 for faster access
                        if self.tier1:
                            await self.tier1.set(
                                session_id,
                                namespace,
                                key,
                                value,
                                ttl=3600  # 1 hour cache
                            )
                        return value
                except Exception as e:
                    logger.error("Tier 2 get failed", error=str(e))

        return None

    async def set(
        self,
        session_id: str,
        namespace: str,
        key: str,
        value: Any,
        tier: MemoryTier = MemoryTier.AUTO,
        ttl: Optional[int] = None
    ) -> None:
        """Set a value in memory.

        Args:
            session_id: Session ID
            namespace: Key namespace
            key: The key
            value: Value to store
            tier: Which tier to use (default: AUTO)
            ttl: Optional TTL for Tier 1
        """
        if tier == MemoryTier.TIER_1 or tier == MemoryTier.AUTO:
            if self.tier1:
                try:
                    await self.tier1.set(session_id, namespace, key, value, ttl)
                    if tier == MemoryTier.TIER_1:
                        return
                except Exception as e:
                    if tier == MemoryTier.TIER_1:
                        raise
                    logger.warning("Tier 1 set failed, falling back to Tier 2", error=str(e))

        if tier == MemoryTier.TIER_2 or tier == MemoryTier.AUTO:
            if self.tier2:
                await self.tier2.set(session_id, namespace, key, value)
            else:
                raise TierNotAvailableError("tier2", "Tier 2 not configured")

    async def delete(
        self,
        session_id: str,
        namespace: str,
        key: str,
        tier: MemoryTier = MemoryTier.AUTO
    ) -> bool:
        """Delete a value from memory.

        Args:
            session_id: Session ID
            namespace: Key namespace
            key: The key
            tier: Which tier to use

        Returns:
            True if deleted from any tier
        """
        deleted = False

        if tier == MemoryTier.TIER_1 or tier == MemoryTier.AUTO:
            if self.tier1:
                try:
                    if await self.tier1.delete(session_id, namespace, key):
                        deleted = True
                except Exception as e:
                    logger.warning("Tier 1 delete failed", error=str(e))

        if tier == MemoryTier.TIER_2 or tier == MemoryTier.AUTO:
            if self.tier2:
                try:
                    if await self.tier2.delete(session_id, namespace, key):
                        deleted = True
                except Exception as e:
                    logger.error("Tier 2 delete failed", error=str(e))

        return deleted

    async def list_keys(
        self,
        session_id: str,
        namespace: Optional[str] = None,
        tier: MemoryTier = MemoryTier.AUTO
    ) -> list[str]:
        """List keys in memory.

        Args:
            session_id: Session ID
            namespace: Optional namespace filter
            tier: Which tier to use

        Returns:
            List of keys
        """
        keys = set()

        if tier == MemoryTier.TIER_1 or tier == MemoryTier.AUTO:
            if self.tier1:
                try:
                    tier1_keys = await self.tier1.list_keys(session_id, namespace)
                    keys.update(tier1_keys)
                except Exception as e:
                    logger.warning("Tier 1 list_keys failed", error=str(e))

        if tier == MemoryTier.TIER_2 or tier == MemoryTier.AUTO:
            if self.tier2:
                try:
                    tier2_keys = await self.tier2.list_keys(session_id, namespace)
                    keys.update(tier2_keys)
                except Exception as e:
                    logger.error("Tier 2 list_keys failed", error=str(e))

        return sorted(list(keys))

    async def clear_session(self, session_id: str) -> dict[str, int]:
        """Clear all data for a session.

        Args:
            session_id: Session ID

        Returns:
            Dict with counts of deleted items per tier
        """
        results = {}

        if self.tier1:
            try:
                results["tier1"] = await self.tier1.clear_session(session_id)
            except Exception as e:
                logger.error("Tier 1 clear_session failed", error=str(e))
                results["tier1"] = 0

        if self.tier2:
            try:
                results["tier2"] = await self.tier2.clear_session(session_id)
            except Exception as e:
                logger.error("Tier 2 clear_session failed", error=str(e))
                results["tier2"] = 0

        return results

    async def persist(
        self,
        session_id: str,
        namespace: str,
        key: str
    ) -> bool:
        """Persist a Tier 1 value to Tier 2.

        Args:
            session_id: Session ID
            namespace: Key namespace
            key: The key

        Returns:
            True if persisted successfully
        """
        if not self.tier1 or not self.tier2:
            logger.warning("Cannot persist: both tiers required")
            return False

        try:
            value = await self.tier1.get(session_id, namespace, key)
            if value is None:
                return False

            await self.tier2.set(session_id, namespace, key, value)
            logger.debug(
                "Value persisted to Tier 2",
                session_id=session_id,
                namespace=namespace,
                key=key
            )
            return True

        except Exception as e:
            logger.error("Failed to persist value", error=str(e))
            return False

    async def warm_cache(
        self,
        session_id: str,
        namespace: Optional[str] = None
    ) -> int:
        """Warm Tier 1 cache from Tier 2.

        Args:
            session_id: Session ID
            namespace: Optional namespace to warm

        Returns:
            Number of items warmed
        """
        if not self.tier1 or not self.tier2:
            return 0

        try:
            keys = await self.tier2.list_keys(session_id, namespace)
            count = 0

            for full_key in keys:
                ns, key = full_key.split(":", 1) if ":" in full_key else (namespace, full_key)
                value = await self.tier2.get(session_id, ns, key)
                if value is not None:
                    await self.tier1.set(session_id, ns, key, value, ttl=3600)
                    count += 1

            logger.info(
                "Cache warmed from Tier 2",
                session_id=session_id,
                namespace=namespace,
                count=count
            )
            return count

        except Exception as e:
            logger.error("Failed to warm cache", error=str(e))
            return 0

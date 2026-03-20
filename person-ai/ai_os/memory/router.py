"""Memory backend router.

Provides factory functions to instantiate the correct memory backend
based on configuration settings.
"""

from typing import Optional

import redis.asyncio as redis
import structlog
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from ai_os.config import settings, MemoryBackend
from ai_os.memory.working import Tier1Memory
from ai_os.memory.session import Tier2Memory
from ai_os.memory.file_backend import FileMemoryBackend
from ai_os.memory.client import MemoryClient

logger = structlog.get_logger()

# Module-level cache for clients
_tier1_client: Optional[MemoryClient] = None
_tier2_client: Optional[MemoryClient] = None
_redis_pool: Optional[redis.Redis] = None
_async_session_factory: Optional[async_sessionmaker] = None


async def get_redis_pool() -> redis.Redis:
    """Get or create Redis connection pool.

    Returns:
        Redis client instance

    Raises:
        ConnectionError: If Redis is not available
    """
    global _redis_pool

    if _redis_pool is None:
        if not settings.redis_url:
            raise ConnectionError(
                "Redis URL not configured. "
                "Set REDIS_URL or use MEMORY_BACKEND=local"
            )

        try:
            _redis_pool = redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                health_check_interval=30
            )
            # Test connection
            await _redis_pool.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.error("Failed to connect to Redis", error=str(e))
            raise ConnectionError(f"Failed to connect to Redis: {e}")

    return _redis_pool


async def get_async_session_factory() -> async_sessionmaker:
    """Get or create async session factory for database.

    Returns:
        Async session factory
    """
    global _async_session_factory

    if _async_session_factory is None:
        engine = create_async_engine(
            settings.database_url,
            echo=settings.log_level == "DEBUG",
            future=True
        )
        _async_session_factory = async_sessionmaker(
            engine,
            expire_on_commit=False
        )
        logger.info("Database engine initialized", url=settings.database_url)

    return _async_session_factory


async def create_tier1_memory() -> MemoryClient:
    """Create Tier 1 memory client based on configuration.

    Returns:
        MemoryClient instance (Tier1Memory for Redis, FileMemoryBackend for local)

    Raises:
        ConnectionError: If configured backend is not available
    """
    if settings.memory_backend == MemoryBackend.REDIS:
        redis_client = await get_redis_pool()
        return Tier1Memory(
            redis_client=redis_client,
            default_ttl=settings.memory_default_ttl
        )
    elif settings.memory_backend == MemoryBackend.LOCAL:
        return FileMemoryBackend(
            base_dir=settings.memory_dir,
            default_ttl=settings.memory_default_ttl,
            max_size=settings.memory_max_size
        )
    else:
        raise ValueError(f"Unknown memory backend: {settings.memory_backend}")


async def create_tier2_memory() -> MemoryClient:
    """Create Tier 2 memory client based on configuration.

    In local mode, Tier 2 uses the same file-based backend as Tier 1
    but with different persistence characteristics.

    Returns:
        MemoryClient instance (Tier2Memory for Redis mode, FileMemoryBackend for local)
    """
    if settings.memory_backend == MemoryBackend.REDIS:
        session_factory = await get_async_session_factory()
        return Tier2Memory(session_factory=session_factory)
    elif settings.memory_backend == MemoryBackend.LOCAL:
        # In local mode, use file-based storage for Tier 2 as well
        # Use a subdirectory to separate from Tier 1 if needed
        tier2_dir = settings.memory_dir / "tier2"
        return FileMemoryBackend(
            base_dir=tier2_dir,
            default_ttl=None,  # No TTL for Tier 2 (persistent)
            max_size=settings.memory_max_size
        )
    else:
        raise ValueError(f"Unknown memory backend: {settings.memory_backend}")


async def get_tier1_memory() -> MemoryClient:
    """Get or create Tier 1 memory client.

    Returns:
        MemoryClient instance for Tier 1
    """
    global _tier1_client

    if _tier1_client is None:
        _tier1_client = await create_tier1_memory()
        logger.info(
            "Tier 1 memory initialized",
            backend=settings.memory_backend.value
        )

    return _tier1_client


async def get_tier2_memory() -> MemoryClient:
    """Get or create Tier 2 memory client.

    Returns:
        MemoryClient instance for Tier 2
    """
    global _tier2_client

    if _tier2_client is None:
        _tier2_client = await create_tier2_memory()
        logger.info(
            "Tier 2 memory initialized",
            backend=settings.memory_backend.value
        )

    return _tier2_client


async def close_memory_connections() -> None:
    """Close all memory backend connections.

    Should be called during application shutdown.
    """
    global _tier1_client, _tier2_client, _redis_pool, _async_session_factory

    # Close Redis connection
    if _redis_pool:
        try:
            await _redis_pool.close()
            logger.info("Redis connection closed")
        except Exception as e:
            logger.warning("Error closing Redis connection", error=str(e))
        finally:
            _redis_pool = None

    # Clear client references (file-based doesn't need explicit closing)
    _tier1_client = None
    _tier2_client = None
    _async_session_factory = None

    logger.info("Memory connections closed")


async def validate_memory_backends() -> dict:
    """Validate that configured memory backends are available.

    Returns:
        Dict with validation results

    Raises:
        ConnectionError: If a required backend is not available
    """
    results = {
        "tier1": {"status": "unknown", "backend": settings.memory_backend.value},
        "tier2": {"status": "unknown", "backend": settings.memory_backend.value},
    }

    # Validate Tier 1
    if settings.memory_backend == MemoryBackend.REDIS:
        try:
            redis_client = await get_redis_pool()
            await redis_client.ping()
            results["tier1"]["status"] = "connected"
            results["tier1"]["details"] = "Redis connection successful"
        except Exception as e:
            results["tier1"]["status"] = "error"
            results["tier1"]["error"] = str(e)
            raise ConnectionError(f"Redis memory backend not available: {e}")
    else:
        # File-based - ensure directory exists
        settings.memory_dir.mkdir(parents=True, exist_ok=True)
        results["tier1"]["status"] = "ready"
        results["tier1"]["details"] = f"File-based storage at {settings.memory_dir}"

    # Validate Tier 2
    if settings.memory_backend == MemoryBackend.REDIS:
        try:
            session_factory = await get_async_session_factory()
            # Test database connection
            async with session_factory() as session:
                from sqlalchemy import text
                await session.execute(text("SELECT 1"))
            results["tier2"]["status"] = "connected"
            results["tier2"]["details"] = "Database connection successful"
        except Exception as e:
            results["tier2"]["status"] = "error"
            results["tier2"]["error"] = str(e)
            raise ConnectionError(f"Database memory backend not available: {e}")
    else:
        # File-based
        tier2_dir = settings.memory_dir / "tier2"
        tier2_dir.mkdir(parents=True, exist_ok=True)
        results["tier2"]["status"] = "ready"
        results["tier2"]["details"] = f"File-based storage at {tier2_dir}"

    return results


def reset_memory_clients() -> None:
    """Reset memory client cache.

    Useful for testing to ensure fresh clients.
    """
    global _tier1_client, _tier2_client, _redis_pool, _async_session_factory
    _tier1_client = None
    _tier2_client = None
    _redis_pool = None
    _async_session_factory = None

"""Integration tests for memory stack."""

import pytest
import pytest_asyncio
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from ai_os.memory.tier1 import Tier1Memory
from ai_os.memory.tier2 import Tier2Memory
from ai_os.memory.stack import MemoryStack, MemoryTier


@pytest_asyncio.fixture
async def redis_client():
    """Create Redis client for testing."""
    client = redis.Redis(host='localhost', port=6379, db=15, decode_responses=False)
    try:
        await client.ping()
        yield client
    except redis.ConnectionError:
        pytest.skip("Redis not available")
    finally:
        await client.flushdb()
        await client.close()


@pytest_asyncio.fixture
async def db_session():
    """Create database session for testing."""
    engine = create_async_engine("postgresql+asyncpg://aios:aios@localhost:5432/aios_test")
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(lambda conn: None)  # Create tables if needed

    async with async_session() as session:
        yield session


@pytest_asyncio.fixture
async def memory_stack(redis_client, db_session):
    """Create memory stack for testing."""
    tier1 = Tier1Memory(redis_client)
    tier2 = Tier2Memory(lambda: db_session)
    stack = MemoryStack(tier1=tier1, tier2=tier2)
    return stack


@pytest.mark.asyncio
async def test_tier1_operations(memory_stack):
    """Test Tier 1 memory operations."""
    session_id = "test-session-1"

    # Set value
    await memory_stack.set(
        session_id,
        "test",
        "key1",
        {"data": "value1"},
        tier=MemoryTier.TIER_1,
        ttl=60
    )

    # Get value
    value = await memory_stack.get(session_id, "test", "key1", tier=MemoryTier.TIER_1)
    assert value == {"data": "value1"}

    # Delete value
    deleted = await memory_stack.delete(session_id, "test", "key1", tier=MemoryTier.TIER_1)
    assert deleted is True

    # Verify deletion
    value = await memory_stack.get(session_id, "test", "key1", tier=MemoryTier.TIER_1)
    assert value is None


@pytest.mark.asyncio
async def test_auto_tier_selection(memory_stack):
    """Test automatic tier selection."""
    session_id = "test-session-2"

    # Set with auto tier
    await memory_stack.set(
        session_id,
        "auto",
        "key1",
        "test_value",
        tier=MemoryTier.AUTO
    )

    # Get with auto tier (should find in Tier 1)
    value = await memory_stack.get(session_id, "auto", "key1", tier=MemoryTier.AUTO)
    assert value == "test_value"


@pytest.mark.asyncio
async def test_clear_session(memory_stack):
    """Test clearing session data."""
    session_id = "test-session-3"

    # Add data
    await memory_stack.set(session_id, "ns1", "key1", "value1", tier=MemoryTier.TIER_1, ttl=60)
    await memory_stack.set(session_id, "ns2", "key2", "value2", tier=MemoryTier.TIER_1, ttl=60)

    # Clear session
    results = await memory_stack.clear_session(session_id)
    assert results["tier1"] == 2

    # Verify cleared
    value = await memory_stack.get(session_id, "ns1", "key1", tier=MemoryTier.TIER_1)
    assert value is None


@pytest.mark.asyncio
async def test_list_keys(memory_stack):
    """Test listing keys."""
    session_id = "test-session-4"

    # Add data
    await memory_stack.set(session_id, "ns1", "key1", "value1", tier=MemoryTier.TIER_1, ttl=60)
    await memory_stack.set(session_id, "ns1", "key2", "value2", tier=MemoryTier.TIER_1, ttl=60)
    await memory_stack.set(session_id, "ns2", "key3", "value3", tier=MemoryTier.TIER_1, ttl=60)

    # List all keys
    keys = await memory_stack.list_keys(session_id, tier=MemoryTier.TIER_1)
    assert len(keys) == 3
    assert "ns1:key1" in keys
    assert "ns1:key2" in keys
    assert "ns2:key3" in keys

    # List with namespace filter
    keys = await memory_stack.list_keys(session_id, namespace="ns1", tier=MemoryTier.TIER_1)
    assert len(keys) == 2
    assert all(k.startswith("ns1:") for k in keys)

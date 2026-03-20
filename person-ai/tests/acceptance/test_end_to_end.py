"""End-to-end acceptance tests."""

import pytest
import pytest_asyncio
import asyncio


@pytest.mark.asyncio
@pytest.mark.slow
async def test_full_workflow():
    """Test complete workflow from session creation to tool execution."""
    # This is a placeholder for a full end-to-end test
    # In production, this would test:
    # 1. Session creation
    # 2. Memory operations
    # 3. Tool execution with safety checks
    # 4. Model generation
    # 5. Task queue processing
    # 6. Session cleanup

    # For now, just verify the imports work
    from ai_os.api.gateway import create_api
    from ai_os.memory.stack import MemoryStack
    from ai_os.models.router import ModelRouter
    from ai_os.tools.executor import ToolExecutor
    from ai_os.safety.harm_classifier import HarmClassifier
    from ai_os.queue.streams import TaskQueue

    assert create_api is not None
    assert MemoryStack is not None
    assert ModelRouter is not None
    assert ToolExecutor is not None
    assert HarmClassifier is not None
    assert TaskQueue is not None


@pytest.mark.asyncio
@pytest.mark.slow
async def test_safety_gate_blocks_harmful_action():
    """Test that safety gate blocks harmful actions."""
    from ai_os.safety.harm_classifier import HarmClassifier, ActionProposal
    from ai_os.core.exceptions import HarmfulActionError

    classifier = HarmClassifier()

    proposal = ActionProposal(
        action_type="bash",
        action_details={"command": "rm -rf /"},
        agent_id="test-agent",
        session_id="test-session"
    )

    with pytest.raises(HarmfulActionError):
        await classifier.check(proposal)


@pytest.mark.asyncio
@pytest.mark.slow
async def test_circuit_breaker_opens_after_failures():
    """Test circuit breaker opens after threshold failures."""
    from ai_os.safety.circuit_breaker import CircuitBreaker, CircuitState

    cb = CircuitBreaker(failure_threshold=3, recovery_timeout=60)

    # Record failures
    cb.record_failure()
    cb.record_failure()
    assert cb.state == CircuitState.CLOSED

    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    assert cb.can_execute() is False


@pytest.mark.asyncio
@pytest.mark.slow
async def test_memory_tier_promotion():
    """Test that values are promoted from Tier 2 to Tier 1."""
    # This would require full Redis and PostgreSQL setup
    # Placeholder for the test logic
    pytest.skip("Requires full infrastructure setup")

"""Phase 4 acceptance test: Fibonacci function implementation."""

import pytest
import asyncio
from ai_os.agents.factory import get_agent_factory
from ai_os.agents.base import AgentConfig, AgentContext


@pytest.mark.asyncio
@pytest.mark.slow
@pytest.mark.acceptance
@pytest.mark.phase4
async def test_fibonacci_implementation():
    """Test that CodingAgent can implement a Fibonacci function."""
    # Create a coding agent
    factory = get_agent_factory()
    config = AgentConfig(
        name="test-coding-agent",
        agent_type="coding",
        model="default",
        max_iterations=10,
        timeout_seconds=300.0,
        memory_limit_mb=512,
        permissions=["shell", "file_read", "file_write", "test"]
    )
    context = AgentContext(session_id="test-session")
    agent = factory.create("coding", config, context)
    
    # Initialize the agent
    await agent.initialize()
    
    # Define the task
    task = {
        "description": "Write a Python function to compute the nth Fibonacci number using recursion with memoization",
        "language": "python",
        "include_tests": True,
        "context": {}
    }
    
    # Execute the task
    result = await agent.execute(task)
    
    # Verify the result indicates success
    assert result["status"] == "success"
    assert "result" in result
    
    # Verify that code was generated
    generated_content = result["result"]
    assert "fibonacci" in str(generated_content).lower()
    
    # Clean up
    await agent.cleanup()
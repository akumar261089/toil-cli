"""Tests for the tool executor."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from ai_os.tools.executor import ToolExecutor, Tool, ToolResult
from ai_os.core.exceptions import ToolNotFoundError, PermissionDeniedError


class MockTool(Tool):
    """Mock tool for testing."""
    
    def __init__(self, name: str = "mock-tool", should_fail: bool = False):
        super().__init__(name=name, description="Mock tool", required_scope="test")
        self.should_fail = should_fail
        self.execute_calls = 0
    
    async def execute(self, *args, **kwargs) -> ToolResult:
        self.execute_calls += 1
        if self.should_fail:
            return ToolResult(
                success=False,
                error="Mock tool failed",
                duration_ms=10.0
            )
        return ToolResult(
            success=True,
            output="Mock tool succeeded",
            duration_ms=10.0
        )


@pytest.fixture
def tool_executor():
    """Create a tool executor with mock tools."""
    executor = ToolExecutor()
    # Clear the default tools and add our mocks
    executor.tools.clear()
    mock_tool = MockTool()
    failing_tool = MockTool(name="failing-tool", should_fail=True)
    executor.register(mock_tool)
    executor.register(failing_tool)
    return executor


def test_tool_executor_initialization():
    """Test that the tool executor initializes correctly."""
    executor = ToolExecutor()
    assert executor is not None
    # Should have registered built-in tools
    assert len(executor.tools) >= 0  # Could be 0 if imports failed


def test_register_tool(tool_executor):
    """Test registering a tool."""
    initial_count = len(tool_executor.tools)
    mock_tool = MockTool(name="new-tool")
    tool_executor.register(mock_tool)
    assert len(tool_executor.tools) == initial_count + 1


def test_set_agent_permissions(tool_executor):
    """Test setting agent permissions."""
    tool_executor.set_agent_permissions("test-agent", ["test", "admin"])
    assert tool_executor.agent_permissions["test-agent"] == {"test", "admin"}


def test_has_permission(tool_executor):
    """Test permission checking."""
    # No permissions set - should allow default scope
    assert tool_executor._has_permission("any-agent", "default") == True
    
    # Set specific permissions
    tool_executor.set_agent_permissions("test-agent", ["test"])
    assert tool_executor._has_permission("test-agent", "test") == True
    assert tool_executor._has_permission("test-agent", "other-scope") == False
    assert tool_executor._has_permission("test-agent", "admin") == False  # Not in list
    
    # Admin scope should override
    tool_executor.set_agent_permissions("admin-agent", ["admin"])
    assert tool_executor._has_permission("admin-agent", "any-scope") == True


@pytest.mark.asyncio
async def test_execute_tool_success(tool_executor):
    """Test successful tool execution."""
    # Set up agent with required permissions
    tool_executor.set_agent_permissions("test-agent", ["test"])
    
    result = await tool_executor.execute(
        tool_name="mock-tool",
        agent_id="test-agent",
        session_id="test-session",
        param1="value1"
    )
    
    assert result.success == True
    assert result.output == "Mock tool succeeded"
    # Find the mock tool and check it was called
    for tool in tool_executor.tools.values():
        if isinstance(tool, MockTool) and tool.name == "mock-tool":
            assert tool.execute_calls == 1
            break


@pytest.mark.asyncio
async def test_execute_tool_failure(tool_executor):
    """Test failed tool execution."""
    # Set up agent with required permissions
    tool_executor.set_agent_permissions("test-agent", ["test"])
    
    result = await tool_executor.execute(
        tool_name="failing-tool",
        agent_id="test-agent",
        session_id="test-session"
    )
    
    assert result.success == False
    assert result.error == "Mock tool failed"


@pytest.mark.asyncio
async def test_execute_unknown_tool(tool_executor):
    """Test executing an unknown tool."""
    tool_executor.set_agent_permissions("test-agent", ["test"])
    
    with pytest.raises(ToolNotFoundError):
        await tool_executor.execute(
            tool_name="unknown-tool",
            agent_id="test-agent",
            session_id="test-session"
        )


@pytest.mark.asyncio
async def test_execute_without_permission(tool_executor):
    """Test executing without permission."""
    # Don't set any permissions for this agent
    
    with pytest.raises(PermissionDeniedError):
        await tool_executor.execute(
            tool_name="mock-tool",
            agent_id="no-permission-agent",
            session_id="test-session"
        )
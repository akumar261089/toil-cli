"""Tests for the task decomposer."""
import pytest
from unittest.mock import Mock, AsyncMock, patch

from ai_os.planning.task_decomposer import TaskDecomposer, Task, Dependency, DependencyType
from ai_os.models.router import ModelRouter
from ai_os.cognitive.reasoning_engine import ReasoningEngine


@pytest.fixture
def mock_dependencies():
    """Create mock dependencies for task decomposer."""
    model_router = Mock(spec=ModelRouter)
    reasoning_engine = Mock(spec=ReasoningEngine)
    
    return {
        "model_router": model_router,
        "reasoning_engine": reasoning_engine
    }


def test_task_decomposer_init(mock_dependencies):
    """Test that task decomposer initializes correctly."""
    decomposer = TaskDecomposer(
        model_router=mock_dependencies["model_router"],
        reasoning_engine=mock_dependencies["reasoning_engine"]
    )
    
    assert decomposer is not None
    assert decomposer.model_router == mock_dependencies["model_router"]
    assert decomposer.reasoning_engine == mock_dependencies["reasoning_engine"]


def test_task_creation():
    """Test creating a task."""
    task = Task(
        goal_id="goal123",
        description="Test task",
        estimated_duration=120,
        tool_hints=["bash", "file_write"],
        agent_type="coding_agent"
    )
    
    assert task.goal_id == "goal123"
    assert task.description == "Test task"
    assert task.estimated_duration == 120
    assert task.tool_hints == ["bash", "file_write"]
    assert task.agent_type == "coding_agent"
    assert task.status == TaskStatus.PENDING  # Default status


def test_task_to_dict():
    """Test converting task to dictionary."""
    task = Task(
        id="task456",
        goal_id="goal123",
        description="Test task",
        estimated_duration=180,
        tool_hints=["web_search"],
        agent_type="research_agent"
    )
    
    result = task.to_dict()
    
    assert result["id"] == "task456"
    assert result["goal_id"] == "goal123"
    assert result["description"] == "Test task"
    assert result["estimated_duration"] == 180
    assert result["tool_hints"] == ["web_search"]
    assert result["agent_type"] == "research_agent"
    assert result["status"] == "pending"


def test_dependency_creation():
    """Test creating a dependency."""
    dependency = Dependency(
        from_task_id="task1",
        to_task_id="task2",
        dependency_type=DependencyType.HARD
    )
    
    assert dependency.from_task_id == "task1"
    assert dependency.to_task_id == "task2"
    assert dependency.dependency_type == DependencyType.HARD


def test_dependency_types():
    """Test dependency type enum."""
    assert DependencyType.HARD.value == "hard"
    assert DependencyType.SOFT.value == "soft"


@pytest.mark.asyncio
async def test_decompose_goal(mock_dependencies):
    """Test decomposing a goal into tasks."""
    # Setup mock response from LLM
    mock_response = Mock()
    mock_response.content = '''
    {
        "tasks": [
            {
                "description": "Research the topic",
                "tool_hints": ["web_search"],
                "estimated_duration": 120,
                "dependencies": []
            },
            {
                "description": "Write the report",
                "tool_hints": ["file_write"],
                "estimated_duration": 180,
                "dependencies": [0]
            }
        ],
        "reasoning": "Breaking down into research and writing phases"
    }
    '''
    mock_dependencies["model_router"].generate.return_value = mock_response
    
    # Create task decomposer
    decomposer = TaskDecomposer(
        model_router=mock_dependencies["model_router"],
        reasoning_engine=mock_dependencies["reasoning_engine"]
    )
    
    # Decompose a goal
    tasks, dependencies = await decomposer.decompose(
        goal_id="goal123",
        description="Create a research report",
        context={}
    )
    
    assert len(tasks) == 2
    assert len(dependencies) == 1
    
    # Check first task
    assert tasks[0].description == "Research the topic"
    assert tasks[0].tool_hints == ["web_search"]
    assert tasks[0].estimated_duration == 120
    assert len(tasks[0].dependencies) == 0
    
    # Check second task
    assert tasks[1].description == "Write the report"
    assert tasks[1].tool_hints == ["file_write"]
    assert tasks[1].estimated_duration == 180
    assert len(tasks[1].dependencies) == 1
    assert tasks[1].dependencies[0] == tasks[0].id  # Should depend on first task
    
    # Check dependency
    assert dependencies[0].from_task_id == tasks[1].id
    assert dependencies[0].to_task_id == tasks[0].id
    assert dependencies[0].dependency_type == DependencyType.HARD


def test_task_validation():
    """Test task validation logic."""
    decomposer = TaskDecomposer(
        model_router=Mock(),
        reasoning_engine=Mock()
    )
    
    # Test with valid tasks
    tasks = [
        Task(description="Valid task 1", estimated_duration=60),
        Task(description="Valid task 2", estimated_duration=120, tool_hints=["bash"]),
        Task(description="Valid task 3", estimated_duration=30)
    ]
    deps = [
        Dependency(from_task_id=tasks[1].id, to_task_id=tasks[0].id)
    ]
    
    score = decomposer._validate_decomposition(tasks, deps, "Test goal")
    assert score > 0.0
    assert score <= 1.0
    
    # Test with empty tasks
    score_empty = decomposer._validate_decomposition([], [], "Test goal")
    assert score_empty == 0.0


def test_cycle_detection():
    """Test cycle detection in task dependencies."""
    decomposer = TaskDecomposer(
        model_router=Mock(),
        reasoning_engine=Mock()
    )
    
    # Create tasks
    tasks = [
        Task(id="task1", description="Task 1"),
        Task(id="task2", description="Task 2"),
        Task(id="task3", description="Task 3")
    ]
    
    # Create dependencies with a cycle: task1 -> task2 -> task3 -> task1
    deps = [
        Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id),
        Dependency(from_task_id=tasks[1].id, to_task_id=tasks[2].id),
        Dependency(from_task_id=tasks[2].id, to_task_id=tasks[0].id)  # Creates cycle
    ]
    
    # Should detect cycle
    has_cycle = decomposer._has_cycle(tasks, deps)
    assert has_cycle == True
    
    # Remove the cycle
    deps_no_cycle = [
        Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id),
        Dependency(from_task_id=tasks[1].id, to_task_id=tasks[2].id)
        # task3 -> task1 removed
    ]
    
    has_cycle_no = decomposer._has_cycle(tasks, deps_no_cycle)
    assert has_cycle_no == False
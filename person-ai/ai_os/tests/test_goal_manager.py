"""Tests for the goal manager."""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

from ai_os.planning.goal_manager import GoalManager, Goal, GoalStatus, ConflictReport, ConflictSeverity
from ai_os.cognitive.reasoning_engine import ReasoningEngine
from ai_os.models.router import ModelRouter


@pytest.fixture
def mock_dependencies():
    """Create mock dependencies for goal manager."""
    db_pool = Mock()
    redis_client = Mock()
    model_router = Mock(spec=ModelRouter)
    reasoning_engine = Mock(spec=ReasoningEngine)
    
    return {
        "db_pool": db_pool,
        "redis_client": redis_client,
        "model_router": model_router,
        "reasoning_engine": reasoning_engine
    }


def test_goal_manager_init(mock_dependencies):
    """Test that goal manager initializes correctly."""
    manager = GoalManager(
        db_pool=mock_dependencies["db_pool"],
        redis_client=mock_dependencies["redis_client"],
        model_router=mock_dependencies["model_router"],
        reasoning_engine=mock_dependencies["reasoning_engine"]
    )
    
    assert manager is not None
    assert manager.db_pool == mock_dependencies["db_pool"]
    assert manager.redis == mock_dependencies["redis_client"]


def test_goal_creation():
    """Test creating a goal."""
    goal = Goal(
        user_id="user123",
        session_id="session456",
        description="Test goal",
        user_priority=8,
        deadline=datetime.utcnow() + timedelta(days=1),
        metadata={"source": "test"}
    )
    
    assert goal.user_id == "user123"
    assert goal.session_id == "session456"
    assert goal.description == "Test goal"
    assert goal.user_priority == 8
    assert goal.status == GoalStatus.PENDING


def test_goal_to_dict():
    """Test converting goal to dictionary."""
    now = datetime.utcnow()
    goal = Goal(
        id="goal123",
        user_id="user123",
        session_id="session456",
        description="Test goal",
        user_priority=5,
        deadline=now,
        status=GoalStatus.ACTIVE,
        computed_priority=1.5,
        created_at=now,
        updated_at=now,
        metadata={"test": "value"}
    )
    
    result = goal.to_dict()
    
    assert result["id"] == "goal123"
    assert result["user_id"] == "user123"
    assert result["description"] == "Test goal"
    assert result["user_priority"] == 5
    assert result["status"] == "active"
    assert result["computed_priority"] == 1.5


def test_conflict_report_creation():
    """Test creating a conflict report."""
    conflict = ConflictReport(
        goal_id="goal1",
        conflicting_goal_ids=["goal2", "goal3"],
        severity=ConflictSeverity.HIGH,
        reason="Resource conflict detected",
        suggested_resolution="Reschedule one of the goals"
    )
    
    assert conflict.goal_id == "goal1"
    assert conflict.conflicting_goal_ids == ["goal2", "goal3"]
    assert conflict.severity == ConflictSeverity.HIGH
    assert conflict.reason == "Resource conflict detected"


def test_goal_status_enum():
    """Test goal status enum values."""
    assert GoalStatus.PENDING.value == "pending"
    assert GoalStatus.ACTIVE.value == "active"
    assert GoalStatus.BLOCKED.value == "blocked"
    assert GoalStatus.COMPLETED.value == "completed"
    assert GoalStatus.CANCELLED.value == "cancelled"
    assert GoalStatus.CONFLICTED.value == "conflicted"


def test_conflict_severity_enum():
    """Test conflict severity enum values."""
    assert ConflictSeverity.HIGH.value == "high"
    assert ConflictSeverity.MEDIUM.value == "medium"
    assert ConflictSeverity.LOW.value == "low"


@pytest.mark.asyncio
async def test_submit_goal(mock_dependencies):
    """Test submitting a goal."""
    # Setup mocks
    mock_dependencies["db_pool"].acquire.return_value.__aenter__.return_value.execute = AsyncMock()
    mock_dependencies["redis_client"].zadd = AsyncMock()
    mock_dependencies["model_router"].generate = AsyncMock()
    mock_dependencies["reasoning_engine"].reason = AsyncMock()
    
    # Create goal manager
    manager = GoalManager(
        db_pool=mock_dependencies["db_pool"],
        redis_client=mock_dependencies["redis_client"],
        model_router=mock_dependencies["model_router"],
        reasoning_engine=mock_dependencies["reasoning_engine"]
    )
    
    # Submit a goal
    goal, conflict = await manager.submit_goal(
        description="Test goal submission",
        user_id="user123",
        session_id="session456",
        user_priority=7
    )
    
    assert goal is not None
    assert goal.description == "Test goal submission"
    assert goal.user_id == "user123"
    assert goal.session_id == "session456"
    assert goal.user_priority == 7
    assert goal.status == GoalStatus.PENDING  # Should start as pending
    assert isinstance(goal.id, str)
    assert len(goal.id) > 0
    
    # Conflict should be None or a ConflictReport
    assert conflict is None or isinstance(conflict, ConflictReport)


def test_compute_priority():
    """Test priority computation."""
    manager = GoalManager()
    
    # Test with no deadline (should use default urgency)
    priority = manager._compute_priority(
        user_priority=5,
        deadline=None,
        created_at=datetime.utcnow()
    )
    
    assert isinstance(priority, float)
    assert priority >= 0.0
    assert priority <= 2.0  # Should be capped
    
    # Test with higher user priority
    priority_high = manager._compute_priority(
        user_priority=10,
        deadline=None,
        created_at=datetime.utcnow()
    )
    
    priority_low = manager._compute_priority(
        user_priority=1,
        deadline=None,
        created_at=datetime.utcnow()
    )
    
    assert priority_high > priority_low


def test_goal_to_dict_method():
    """Test the to_dict method on Goal."""
    now = datetime.utcnow()
    goal = Goal(
        id="test-goal-id",
        user_id="test-user",
        session_id="test-session",
        description="Test goal description",
        user_priority=8,
        deadline=now + timedelta(hours=2),
        status=GoalStatus.PENDING,
        computed_priority=1.2,
        created_at=now,
        updated_at=now,
        metadata={"test_key": "test_value"}
    )
    
    result = goal.to_dict()
    
    assert result["id"] == "test-goal-id"
    assert result["user_id"] == "test-user"
    assert result["session_id"] == "test-session"
    assert result["description"] == "Test goal description"
    assert result["user_priority"] == 8
    assert result["status"] == "pending"
    assert result["computed_priority"] == 1.2
    assert result["metadata"]["test_key"] == "test_value"
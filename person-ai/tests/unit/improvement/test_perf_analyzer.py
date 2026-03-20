"""Tests for PerfAnalyzer."""
import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

from ai_os.improvement.perf_analyzer import PerfAnalyzer, PerformanceReport, RootCause, Improvement, WeakStep
from ai_os.planning.goal_manager import Goal, GoalStatus
from ai_os.persistence.goal_persistence import GoalPersistence
from ai_os.core.model_router import ModelRouter


@pytest.fixture
def mock_model_router():
    """Create a mock model router."""
    return AsyncMock(spec=ModelRouter)


@pytest.fixture
def mock_goal_persistence():
    """Create a mock goal persistence."""
    return AsyncMock(spec=GoalPersistence)


@pytest.fixture
def perf_analyzer(mock_model_router, mock_goal_persistence):
    """Create a PerfAnalyzer instance."""
    return PerfAnalyzer(mock_model_router, mock_goal_persistence)


@pytest.fixture
def sample_goal():
    """Create a sample goal for testing."""
    goal = MagicMock(spec=Goal)
    goal.id = "test-goal-123"
    goal.status = GoalStatus.COMPLETED
    goal.metadata = {
        "error": None,
        "retry_count": 0
    }
    return goal


@pytest.fixture
def failed_goal():
    """Create a failed goal for testing."""
    goal = MagicMock(spec=Goal)
    goal.id = "test-goal-456"
    goal.status = GoalStatus.CANCELLED  # Using CANCELLED as a failure state since FAILED doesn't exist
    goal.metadata = {
        "error": "ModuleNotFoundError: No module named 'pdf_parser'",
        "retry_count": 2
    }
    return goal


class TestPerfAnalyzer:
    """Test PerfAnalyzer class."""
    
    def test_init(self, mock_model_router, mock_goal_persistence):
        """Test PerfAnalyzer initialization."""
        analyzer = PerfAnalyzer(mock_model_router, mock_goal_persistence)
        assert analyzer.model_router == mock_model_router
        assert analyzer.goal_persistence == mock_goal_persistence
        assert analyzer.root_cause_classifier is not None
        assert analyzer.improvement_suggester is not None
    
    @pytest.mark.asyncio
    async def test_analyze_successful_goal(self, perf_analyzer, mock_goal_persistence, sample_goal):
        """Test analyzing a successful goal."""
        # Setup mock
        mock_goal_persistence.load_pending.return_value = [sample_goal]
        
        # Execute
        report = await perf_analyzer.analyze(sample_goal)
        
        # Verify
        assert isinstance(report, PerformanceReport)
        assert report.goal_id == sample_goal.id
        assert report.success == True  # COMPLETED goal should be successful
        assert report.total_duration_ms == 5000  # default value
        assert report.total_cost_usd == 0.01  # default value
        assert len(report.weak_steps) >= 0  # may have retry weak steps
        
        # Verify persistence was called
        mock_goal_persistence.load_pending.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_analyze_failed_goal(self, perf_analyzer, mock_goal_persistence, failed_goal):
        """Test analyzing a failed goal."""
        # Setup mock
        mock_goal_persistence.load_pending.return_value = [failed_goal]
        
        # Execute
        report = await perf_analyzer.analyze(failed_goal)
        
        # Verify
        assert isinstance(report, PerformanceReport)
        assert report.goal_id == failed_goal.id
        assert report.success == False
        
        # Should have at least one weak step for the failure
        assert len(report.weak_steps) >= 1
        
        # Should have root causes
        assert len(report.root_causes) >= 1
        
        # Should have improvements
        assert len(report.improvements) >= 1
        
        # Check that we detected the missing tool issue
        missing_tool_causes = [rc for rc in report.root_causes if rc.category == "MISSING_TOOL"]
        assert len(missing_tool_causes) >= 1
        
        # Check that we suggested creating a tool
        create_tool_improvements = [imp for imp in report.improvements if imp.action == "create_tool"]
        assert len(create_tool_improvements) >= 1
    
    @pytest.mark.asyncio
    async def test_parse_trace_into_weak_steps_success(self, perf_analyzer, sample_goal):
        """Test parsing trace for successful goal."""
        trace_data = {
            "goal_id": sample_goal.id,
            "reasoning_traces": [],
            "agent_messages": [],
            "test_runs": [],
            "goal_info": {}
        }
        
        weak_steps = perf_analyzer._parse_trace_into_weak_steps(trace_data, sample_goal)
        
        # Successful goal with no retries should have no weak steps
        assert len(weak_steps) == 0
    
    @pytest.mark.asyncio
    async def test_parse_trace_into_weak_steps_failure(self, perf_analyzer, failed_goal):
        """Test parsing trace for failed goal."""
        trace_data = {
            "goal_id": failed_goal.id,
            "reasoning_traces": [],
            "agent_messages": [],
            "test_runs": [],
            "goal_info": {}
        }
        
        weak_steps = perf_analyzer._parse_trace_into_weak_steps(trace_data, failed_goal)
        
        # Failed goal should have at least one weak step
        assert len(weak_steps) >= 1
        
        # First weak step should be for goal execution failure
        assert weak_steps[0].step_id == "goal_execution"
        assert weak_steps[0].step_type == "skill_call"
        assert weak_steps[0].severity == "high"
        assert "failed" in weak_steps[0].description.lower()
    
    @pytest.mark.asyncio
    async def test_parse_trace_into_weak_steps_with_retries(self, perf_analyzer):
        """Test parsing trace for goal with retries."""
        goal = MagicMock(spec=Goal)
        goal.id = "test-goal-retries"
        goal.status = GoalStatus.COMPLETED
        goal.metadata = {
            "error": None,
            "retry_count": 3
        }
        
        trace_data = {
            "goal_id": goal.id,
            "reasoning_traces": [],
            "agent_messages": [],
            "test_runs": [],
            "goal_info": {}
        }
        
        weak_steps = perf_analyzer._parse_trace_into_weak_steps(trace_data, goal)
        
        # Should have one weak step for retries
        assert len(weak_steps) == 1
        assert weak_steps[0].step_id == "goal_retries"
        assert weak_steps[0].step_type == "skill_call"
        assert weak_steps[0].description == "Goal required 3 retries"
    
    def test_extract_total_duration_default(self, perf_analyzer):
        """Test extracting total duration returns default."""
        trace_data = {}
        duration = asyncio.run(perf_analyzer._extract_total_duration(trace_data))
        assert duration == 5000  # default value
    
    def test_extract_total_cost_default(self, perf_analyzer):
        """Test extracting total cost returns default."""
        trace_data = {}
        cost = asyncio.run(perf_analyzer._extract_total_cost(trace_data))
        assert cost == 0.01  # default value
    
    @pytest.mark.asyncio
    async def test_persist_report_logs(self, perf_analyzer, sample_goal, caplog):
        """Test that persisting report logs information."""
        # Setup mock
        mock_goal_persistence = AsyncMock(spec=GoalPersistence)
        mock_goal_persistence.load_pending.return_value = [sample_goal]
        perf_analyzer.goal_persistence = mock_goal_persistence
        
        # Execute
        with caplog.at_level("INFO"):
            await perf_analyzer.analyze(sample_goal)
        
        # Check that persistence logging occurred
        assert any("Persisting performance report" in record.message for record in caplog.records)
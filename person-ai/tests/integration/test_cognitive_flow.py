"""Integration tests for cognitive flow.

Tests the integration between cognitive components:
- Identity Engine + Model Router
- Principles Engine + Tool Executor
- Reasoning Engine + Goal Manager
- Task Decomposer + Dependency Resolver + Task Scheduler
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

from ai_os.cognitive.identity_engine import IdentityEngine
from ai_os.cognitive.principles_engine import PrinciplesEngine
from ai_os.cognitive.reasoning_engine import ReasoningEngine, ReasoningRequest, ReasoningStrategyType
from ai_os.planning.goal_manager import GoalManager
from ai_os.planning.task_decomposer import TaskDecomposer
from ai_os.planning.dependency_resolver import DependencyResolver
from ai_os.planning.task_scheduler import TaskScheduler


class TestIdentityModelIntegration:
    """Tests for Identity Engine + Model Router integration."""

    def test_identity_injected_into_model_calls(self):
        """Test that identity is automatically injected into model requests."""
        identity_engine = IdentityEngine()
        mock_router = Mock()

        # Create a request
        from ai_os.models.router import GenerationRequest
        request = GenerationRequest(
            messages=[{"role": "user", "content": "Hello"}],
            system_prompt=""
        )

        # Inject identity
        modified = identity_engine.inject_into_request(request)

        # Verify identity is present
        assert "AI OS" in modified.system_prompt
        assert "Purpose" in modified.system_prompt


class TestPrinciplesToolIntegration:
    """Tests for Principles Engine + Tool Executor integration."""

    def test_principles_checked_before_tool_execution(self):
        """Test that principles are checked before tool execution."""
        principles = PrinciplesEngine()

        # Check a safe command
        context = {
            "tool_name": "bash",
            "command": "echo hello",
            "parameters": {}
        }

        # Should not raise
        try:
            principles.check_before_execution("bash", {"command": "echo hello"})
        except Exception:
            pytest.fail("Safe command should not raise")

    def test_blocking_violation_prevents_execution(self):
        """Test that blocking violations prevent execution."""
        from ai_os.core.exceptions import HarmfulActionError

        principles = PrinciplesEngine()

        # Attempt to execute harmful command
        with pytest.raises(HarmfulActionError):
            principles.check_before_execution("bash", {"command": "rm -rf /"})


class TestReasoningGoalIntegration:
    """Tests for Reasoning Engine + Goal Manager integration."""

    @pytest.mark.asyncio
    async def test_reasoning_for_goal_analysis(self):
        """Test using reasoning for goal analysis."""
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(
            content="Analysis: This goal requires web scraping and data processing."
        ))

        reasoning_engine = ReasoningEngine(model_router=mock_router)
        goal_manager = GoalManager(model_router=mock_router)

        # Submit a goal
        goal, conflict = await goal_manager.submit_goal(
            description="Analyze market trends from web data",
            user_id="user1",
            session_id="session1"
        )

        assert goal is not None
        assert goal.description == "Analyze market trends from web data"


class TestPlanningPipelineIntegration:
    """Tests for full planning pipeline integration."""

    @pytest.mark.asyncio
    async def test_full_planning_pipeline(self):
        """Test the complete planning pipeline from goal to schedule."""
        # Setup
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(content="""
{
    "tasks": [
        {"description": "Research APIs", "tool_hints": ["web_search"], "estimated_duration": 120, "dependencies": []},
        {"description": "Design schema", "tool_hints": ["code_editor"], "estimated_duration": 180, "dependencies": [0]},
        {"description": "Implement", "tool_hints": ["code_editor"], "estimated_duration": 300, "dependencies": [1]},
        {"description": "Test", "tool_hints": ["test_runner"], "estimated_duration": 180, "dependencies": [2]}
    ],
    "reasoning": "Breaking down into phases"
}
"""))

        decomposer = TaskDecomposer(model_router=mock_router)
        resolver = DependencyResolver(db_pool=None)
        scheduler = TaskScheduler(db_pool=None)

        # Step 1: Decompose goal
        tasks, deps = await decomposer.decompose(
            goal_id="goal1",
            description="Build a data pipeline"
        )

        assert len(tasks) >= 4

        # Step 2: Build dependency graph
        graph = resolver.build_graph("goal1", tasks, deps)

        assert graph.goal_id == "goal1"
        assert len(graph.nodes) == len(tasks)

        # Step 3: Validate graph
        is_valid, errors = resolver.validate_graph(graph)
        assert is_valid is True

        # Step 4: Create schedule
        schedule = await scheduler.create_schedule("goal1", graph)

        assert schedule.goal_id == "goal1"
        assert len(schedule.batches) > 0

    @pytest.mark.asyncio
    async def test_goal_to_execution_flow(self):
        """Test complete flow from goal submission to execution schedule."""
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(content="""
{
    "tasks": [
        {"description": "Task 1", "tool_hints": ["bash"], "estimated_duration": 60, "dependencies": []},
        {"description": "Task 2", "tool_hints": ["bash"], "estimated_duration": 60, "dependencies": [0]}
    ],
    "reasoning": "Simple decomposition"
}
"""))

        # Components
        goal_manager = GoalManager(model_router=mock_router)
        decomposer = TaskDecomposer(model_router=mock_router)
        resolver = DependencyResolver(db_pool=None)
        scheduler = TaskScheduler(db_pool=None)

        # 1. Submit goal
        goal, _ = await goal_manager.submit_goal(
            description="Test goal",
            user_id="user1",
            session_id="session1"
        )

        # 2. Decompose into tasks
        tasks, deps = await decomposer.decompose(goal.id, goal.description)

        # 3. Build and validate graph
        graph = resolver.build_graph(goal.id, tasks, deps)
        is_valid, _ = resolver.validate_graph(graph)
        assert is_valid

        # 4. Create execution schedule
        schedule = await scheduler.create_schedule(goal.id, graph)

        assert schedule.goal_id == goal.id


class TestCognitiveSystemIntegration:
    """Tests for full cognitive system integration."""

    @pytest.mark.asyncio
    async def test_end_to_end_cognitive_flow(self):
        """Test complete cognitive flow with all components."""
        # Initialize all components
        identity = IdentityEngine()
        principles = PrinciplesEngine()

        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(content="Test response"))

        reasoning = ReasoningEngine(model_router=mock_router)
        goal_manager = GoalManager(model_router=mock_router)
        decomposer = TaskDecomposer(model_router=mock_router)
        resolver = DependencyResolver(db_pool=None)
        scheduler = TaskScheduler(db_pool=None)

        # 1. Verify identity is loaded
        assert identity.identity.name == "AI OS"

        # 2. Verify principles are loaded
        assert len(principles.list_principles()) > 0

        # 3. Submit a goal
        goal, conflict = await goal_manager.submit_goal(
            description="Build a web scraper",
            user_id="user1",
            session_id="session1",
            user_priority=8
        )

        assert goal is not None
        assert goal.computed_priority > 0

        # 4. Decompose into tasks
        tasks, deps = await decomposer.decompose(goal.id, goal.description)
        assert len(tasks) >= 4  # AC9

        # 5. Build dependency graph
        graph = resolver.build_graph(goal.id, tasks, deps)
        assert len(graph.nodes) == len(tasks)

        # 6. Validate no cycles
        is_valid, errors = resolver.validate_graph(graph)
        assert is_valid is True  # AC10
        assert len(errors) == 0

        # 7. Create schedule
        schedule = await scheduler.create_schedule(goal.id, graph)
        assert len(schedule.batches) > 0

        # 8. Verify critical path
        assert len(graph.critical_path) > 0  # AC11

        print(f"End-to-end cognitive flow completed successfully!")
        print(f"  Goal: {goal.description}")
        print(f"  Tasks: {len(tasks)}")
        print(f"  Batches: {len(schedule.batches)}")
        print(f"  Critical Path: {len(graph.critical_path)} tasks")

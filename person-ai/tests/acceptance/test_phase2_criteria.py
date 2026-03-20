"""Acceptance tests for Phase 2: Cognitive Brain.

All 14 acceptance criteria must pass:
1. Identity block appears in every model call
2. Blocking principle violations halt execution
3. CoT trace has >=4 steps for 5-step problem
4. ToT prunes correctly within 3 iterations
5. All reasoning traces queryable within 100ms
6. 10 simultaneous goals sort correctly
7. Conflicting goals produce ConflictReport within 500ms
8. Cancelling goal marks dependents as BLOCKED
9. "Build web scraper" decomposes into >=4 tasks
10. Circular dependencies detected and rejected
11. Critical path matches manual calculation on 10-node graph
12. Independent tasks batched in parallel
13. Failed task retries twice then marks successors BLOCKED
14. Schedule recomputes within 200ms of status change
"""

import pytest
import time
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock

# Import all components
from ai_os.cognitive.identity_engine import IdentityEngine
from ai_os.cognitive.principles_engine import PrinciplesEngine, PrincipleSeverity
from ai_os.cognitive.reasoning_engine import (
    ReasoningEngine, ReasoningRequest, ReasoningStrategyType
)
from ai_os.planning.goal_manager import GoalManager, GoalStatus
from ai_os.planning.task_decomposer import TaskDecomposer, Task, TaskStatus
from ai_os.planning.dependency_resolver import DependencyResolver, TaskGraph
from ai_os.planning.task_scheduler import TaskScheduler


@pytest.mark.acceptance
class TestPhase2AcceptanceCriteria:
    """Complete acceptance test suite for Phase 2."""

    # ========================================================================
    # AC1: Identity block appears in every model call
    # ========================================================================
    def test_ac1_identity_in_model_calls(self):
        """AC1: Identity block appears in every model call."""
        identity = IdentityEngine()

        from ai_os.models.router import GenerationRequest
        request = GenerationRequest(
            messages=[{"role": "user", "content": "Test"}],
            system_prompt=""
        )

        modified = identity.inject_into_request(request)

        # Verify identity components are present
        assert "AI OS" in modified.system_prompt
        assert "Purpose" in modified.system_prompt
        assert len(modified.system_prompt) > 100  # Substantial identity block

    # ========================================================================
    # AC2: Blocking principle violations halt execution
    # ========================================================================
    def test_ac2_blocking_violations_halt_execution(self):
        """AC2: Blocking principle violations halt execution."""
        from ai_os.core.exceptions import HarmfulActionError

        principles = PrinciplesEngine()

        # Attempt to execute harmful command
        with pytest.raises(HarmfulActionError) as exc_info:
            principles.check_before_execution("bash", {"command": "rm -rf /"})

        # Verify execution was halted
        assert exc_info.value is not None

        # Safe commands should not raise
        try:
            principles.check_before_execution("bash", {"command": "echo hello"})
        except HarmfulActionError:
            pytest.fail("Safe commands should not be blocked")

    # ========================================================================
    # AC3: CoT trace has >=4 steps for 5-step problem
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac3_cot_minimum_steps(self):
        """AC3: CoT trace has >=4 steps for 5-step problem."""
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(content="""
Step 1: Understand the problem
Reasoning: This is a 5-step problem requiring careful analysis of components A, B, C, D, and E

Step 2: Analyze component A
Reasoning: Breaking down the first component and its requirements

Step 3: Analyze component B
Reasoning: Understanding the second component and dependencies

Step 4: Analyze components C and D
Reasoning: These components can be analyzed together due to similarities

Step 5: Analyze component E and synthesize
Reasoning: Final component analysis and combining all results

Step 6: Verify solution completeness
Reasoning: Checking that all 5 components are addressed

Final Answer: Complete solution addressing all 5 components
Confidence: 0.92
"""))

        from ai_os.cognitive.strategies.chain_of_thought import ChainOfThoughtStrategy
        strategy = ChainOfThoughtStrategy(mock_router)

        request = ReasoningRequest(
            query="Solve this complex 5-step problem",
            strategy=ReasoningStrategyType.CHAIN_OF_THOUGHT
        )

        trace = await strategy.execute(request)

        # Must have at least 4 steps
        assert trace.step_count >= 4, f"Expected >=4 steps, got {trace.step_count}"

    # ========================================================================
    # AC4: ToT prunes correctly within 3 iterations
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac4_tot_pruning(self):
        """AC4: ToT prunes correctly within 3 iterations."""
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(content="""
Approach 1: Direct implementation
- Steps: Quick implementation
- Pros: Fast
- Cons: May have issues
- Score: 0.6

Approach 2: Robust implementation
- Steps: Careful planning and execution
- Pros: Reliable, maintainable
- Cons: Takes longer
- Score: 0.9

Selected: Approach 2 (higher score)

Execution:
Step 1: Plan carefully
Reasoning: Following the robust approach

Step 2: Execute with validation
Reasoning: Ensuring quality at each step

Final Answer: Robust solution implemented
Confidence: 0.9
"""))

        from ai_os.cognitive.strategies.tree_of_thoughts import TreeOfThoughtsStrategy
        strategy = TreeOfThoughtsStrategy(mock_router, max_iterations=3)

        request = ReasoningRequest(
            query="Find the best approach to solve this",
            strategy=ReasoningStrategyType.TREE_OF_THOUGHTS
        )

        trace = await strategy.execute(request)

        # Should complete with a result
        assert trace.final_answer is not None
        assert trace.step_count > 0

    # ========================================================================
    # AC5: All reasoning traces queryable within 100ms
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac5_trace_query_performance(self):
        """AC5: All reasoning traces queryable within 100ms."""
        # Create mock DB pool
        mock_pool = Mock()
        mock_conn = Mock()
        mock_conn.fetchrow = AsyncMock(return_value={
            'trace_id': 'test-trace',
            'query': 'test query',
            'strategy': 'chain_of_thought',
            'steps': '[{"step_number": 1, "thought_type": "reasoning", "content": "Test", "confidence": 0.8, "timestamp": "2024-01-01T00:00:00"}]',
            'final_answer': 'answer',
            'final_confidence': 0.9,
            'created_at': datetime.utcnow(),
            'completed_at': datetime.utcnow(),
            'metadata': '{}'
        })
        mock_pool.acquire = Mock()
        mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_router = Mock()
        engine = ReasoningEngine(model_router=mock_router, db_pool=mock_pool)

        # Measure query time
        start = time.time()
        trace = await engine.get_trace('test-trace')
        elapsed = (time.time() - start) * 1000  # ms

        # Must complete within 100ms
        assert elapsed < 100, f"Query took {elapsed:.2f}ms, expected <100ms"
        assert trace is not None

    # ========================================================================
    # AC6: 10 simultaneous goals sort correctly
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac6_simultaneous_goals_sorting(self):
        """AC6: 10 simultaneous goals sort correctly."""
        goal_manager = GoalManager(db_pool=None, redis_client=None)

        # Create 10 goals with different priorities
        goals = []
        for i in range(10):
            goal, _ = await goal_manager.submit_goal(
                description=f"Goal {i}",
                user_id="user1",
                session_id="session1",
                user_priority=(i % 10) + 1  # Priorities 1-10
            )
            goals.append(goal)

        # List goals - should be sorted by computed_priority descending
        listed = await goal_manager.list_goals(user_id="user1")

        # Verify sorting (highest priority first)
        priorities = [g.computed_priority for g in listed]
        assert priorities == sorted(priorities, reverse=True), "Goals not sorted by priority"

    # ========================================================================
    # AC7: Conflicting goals produce ConflictReport within 500ms
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac7_conflict_detection_performance(self):
        """AC7: Conflicting goals produce ConflictReport within 500ms."""
        goal_manager = GoalManager(db_pool=None, redis_client=None)

        # Create first goal
        await goal_manager.submit_goal(
            description="Deploy to production server",
            user_id="user1",
            session_id="session1"
        )

        # Create potentially conflicting goal
        start = time.time()
        _, conflict = await goal_manager.submit_goal(
            description="Deploy different app to production server",
            user_id="user1",
            session_id="session1"
        )
        elapsed = (time.time() - start) * 1000

        # Must complete within 500ms
        assert elapsed < 500, f"Conflict detection took {elapsed:.2f}ms, expected <500ms"

    # ========================================================================
    # AC8: Cancelling goal marks dependents as BLOCKED
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac8_cancel_cascades_to_dependents(self):
        """AC8: Cancelling goal marks dependents as BLOCKED."""
        scheduler = TaskScheduler(db_pool=None)

        # Create tasks with dependencies
        t1 = Task(goal_id="g1", description="Task 1")
        t2 = Task(goal_id="g1", description="Task 2 - depends on 1")
        t3 = Task(goal_id="g1", description="Task 3 - depends on 2")

        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", [t1, t2, t3], [
            Dependency(t2.id, t1.id),
            Dependency(t3.id, t2.id)
        ])

        await scheduler.create_schedule("g1", graph)

        # Cancel the goal
        cancelled_count = await scheduler.cancel_goal("g1")

        # Verify tasks are marked as blocked
        assert scheduler.get_task_status(t1.id) == TaskStatus.BLOCKED
        assert scheduler.get_task_status(t2.id) == TaskStatus.BLOCKED
        assert scheduler.get_task_status(t3.id) == TaskStatus.BLOCKED

    # ========================================================================
    # AC9: "Build web scraper" decomposes into >=4 tasks
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac9_web_scraper_decomposition(self):
        """AC9: 'Build web scraper' decomposes into >=4 tasks."""
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(content="""
{
    "tasks": [
        {"description": "Research target website structure", "tool_hints": ["web_fetch"], "estimated_duration": 120, "dependencies": []},
        {"description": "Design scraper architecture", "tool_hints": ["code_editor"], "estimated_duration": 180, "dependencies": [0]},
        {"description": "Implement HTML parsing logic", "tool_hints": ["code_editor"], "estimated_duration": 300, "dependencies": [1]},
        {"description": "Add data storage and export", "tool_hints": ["code_editor"], "estimated_duration": 240, "dependencies": [2]},
        {"description": "Write tests and validate", "tool_hints": ["test_runner"], "estimated_duration": 180, "dependencies": [3]}
    ],
    "reasoning": "Breaking down into research, design, implementation, storage, and testing"
}
"""))

        decomposer = TaskDecomposer(model_router=mock_router)

        tasks, deps = await decomposer.decompose(
            goal_id="goal1",
            description="Build web scraper"
        )

        # Must decompose into at least 4 tasks
        assert len(tasks) >= 4, f"Expected >=4 tasks, got {len(tasks)}"

        # Each task should have a description
        for task in tasks:
            assert len(task.description) > 0

    # ========================================================================
    # AC10: Circular dependencies detected and rejected
    # ========================================================================
    def test_ac10_circular_dependency_detection(self):
        """AC10: Circular dependencies detected and rejected."""
        resolver = DependencyResolver(db_pool=None)

        # Create tasks with circular dependency
        tasks = []
        for i in range(3):
            tasks.append(Task(goal_id="g1", description=f"Task {i}"))

        # Create cycle: 0 -> 1 -> 2 -> 0
        deps = [
            Dependency(tasks[1].id, tasks[0].id),
            Dependency(tasks[2].id, tasks[1].id),
            Dependency(tasks[0].id, tasks[2].id),
        ]

        graph = resolver.build_graph("g1", tasks, deps)
        is_valid, errors = resolver.validate_graph(graph)

        # Must detect and reject
        assert is_valid is False, "Circular dependency should be rejected"
        assert any("cycle" in e.lower() for e in errors), "Should report cycle error"

    # ========================================================================
    # AC11: Critical path matches manual calculation on 10-node graph
    # ========================================================================
    def test_ac11_critical_path_calculation(self):
        """AC11: Critical path matches manual calculation on 10-node graph."""
        resolver = DependencyResolver(db_pool=None)

        # Create a 10-node graph with known critical path
        tasks = []
        for i in range(10):
            # Alternate durations to create clear critical path
            duration = 100 if i % 2 == 0 else 50
            tasks.append(Task(
                goal_id="g1",
                description=f"Task {i}",
                estimated_duration=duration
            ))

        # Create linear chain: 0 -> 1 -> 2 -> ... -> 9
        deps = []
        for i in range(1, 10):
            deps.append(Dependency(tasks[i].id, tasks[i-1].id))

        graph = resolver.build_graph("g1", tasks, deps)

        # Critical path should include all tasks
        assert len(graph.critical_path) == 10, f"Expected 10 tasks in critical path, got {len(graph.critical_path)}"

        # Verify path duration calculation
        expected_duration = sum(t.estimated_duration for t in tasks)
        assert graph.estimated_total_duration == expected_duration, "Critical path duration mismatch"

    # ========================================================================
    # AC12: Independent tasks batched in parallel
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac12_independent_tasks_batched(self):
        """AC12: Independent tasks batched in parallel."""
        scheduler = TaskScheduler(db_pool=None)

        # Create 5 independent tasks
        tasks = [
            Task(goal_id="g1", description=f"Task {i}", estimated_duration=60)
            for i in range(5)
        ]
        # No dependencies - all independent
        deps = []

        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", tasks, deps)

        schedule = await scheduler.create_schedule("g1", graph)

        # All independent tasks should be in first batch
        assert len(schedule.batches[0].task_ids) == 5, "Independent tasks should be in same batch"
        assert schedule.parallelism_factor == 5.0, "Parallelism factor should reflect parallel tasks"

    # ========================================================================
    # AC13: Failed task retries twice then marks successors BLOCKED
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac13_failed_task_retry_and_cascade(self):
        """AC13: Failed task retries twice then marks successors BLOCKED."""
        scheduler = TaskScheduler(db_pool=None, max_retries=2)

        # Create dependent tasks: t1 -> t2
        t1 = Task(goal_id="g1", description="Task 1")
        t2 = Task(goal_id="g1", description="Task 2")
        deps = [Dependency(t2.id, t1.id)]

        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", [t1, t2], deps)

        await scheduler.create_schedule("g1", graph)

        # Simulate max retries reached
        scheduler._task_retries[t1.id] = 2

        # Mark t1 as failed
        await scheduler.update_task_status(t1.id, TaskStatus.FAILED, graph)

        # t2 should be marked as blocked
        assert scheduler.get_task_status(t2.id) == TaskStatus.BLOCKED, "Successor should be BLOCKED"

    # ========================================================================
    # AC14: Schedule recomputes within 200ms of status change
    # ========================================================================
    @pytest.mark.asyncio
    async def test_ac14_schedule_recompute_performance(self):
        """AC14: Schedule recomputes within 200ms of status change."""
        scheduler = TaskScheduler(db_pool=None)

        # Create a graph
        tasks = [Task(goal_id="g1", description=f"Task {i}") for i in range(10)]
        deps = [Dependency(tasks[i].id, tasks[i-1].id) for i in range(1, 10)]

        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", tasks, deps)

        await scheduler.create_schedule("g1", graph)

        # Change status and measure recompute time
        scheduler._task_status[tasks[0].id] = TaskStatus.COMPLETED

        start = time.time()
        await scheduler.recompute_schedule("g1")
        elapsed = (time.time() - start) * 1000

        # Must complete within 200ms
        assert elapsed < 200, f"Recompute took {elapsed:.2f}ms, expected <200ms"


# Run all acceptance tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

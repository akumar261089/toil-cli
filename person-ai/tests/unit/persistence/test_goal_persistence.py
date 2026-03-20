"""Unit tests for GoalPersistence."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock

from ai_os.persistence.goal_persistence import GoalPersistence
from ai_os.planning.goal_manager import Goal, GoalStatus


class TestGoalPersistence:
    """Tests for GoalPersistence."""

    @pytest.fixture
    def mock_db_pool(self):
        """Create a mock database pool."""
        return AsyncMock()

    @pytest.fixture
    def goal_persistence(self, mock_db_pool):
        """Create a GoalPersistence instance."""
        return GoalPersistence(db_pool=mock_db_pool)

    @pytest.fixture
    def sample_goals(self):
        """Create sample goal objects."""
        goals = []
        for i in range(3):
            goal = Goal(
                id=f"goal-{i}",
                user_id="user1",
                session_id="session1" if i < 2 else "session2",
                description=f"Test goal {i}",
                user_priority=5 + i,
                deadline=datetime.utcnow() + timedelta(hours=24),
                status=GoalStatus.PENDING,
                metadata={"test": True}
            )
            goals.append(goal)
        return goals

    @pytest.mark.asyncio
    async def test_load_pending_no_session_filter(self, goal_persistence, mock_db_pool, sample_goals):
        """Test loading pending goals without session filter."""
        # Mock database response
        mock_rows = []
        for goal in sample_goals:
            mock_row = Mock()
            mock_row.id = goal.id
            mock_row.user_id = goal.user_id
            mock_row.session_id = goal.session_id
            mock_row.description = goal.description
            mock_row.user_priority = goal.user_priority
            mock_row.deadline = goal.deadline
            mock_row.status = goal.status.value
            mock_row.computed_priority = goal.computed_priority
            mock_row.created_at = goal.created_at
            mock_row.updated_at = goal.updated_at
            mock_row.metadata = goal.metadata
            mock_rows.append(mock_row)
        
        mock_db_pool.acquire.return_value.__aenter__.return_value.fetch.return_value = mock_rows
        
        # Call the method
        goals = await goal_persistence.load_pending()
        
        # Assertions
        assert len(goals) == 3
        assert goals[0].id == "goal-0"
        assert goals[1].id == "goal-1"
        assert goals[2].id == "goal-2"
        
        # Verify the query was called correctly
        mock_db_pool.acquire.assert_called_once()
        mock_db_pool.acquire.return_value.__aenter__.return_value.fetch.assert_called_once_with(
            """
            SELECT * FROM goals 
            WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED')
            """
        )

    @pytest.mark.asyncio
    async def test_load_pending_with_session_filter(self, goal_persistence, mock_db_pool, sample_goals):
        """Test loading pending goals with session filter."""
        # Mock database response for session1 only (2 goals)
        mock_rows = []
        for goal in sample_goals:
            if goal.session_id == "session1":
                mock_row = Mock()
                mock_row.id = goal.id
                mock_row.user_id = goal.user_id
                mock_row.session_id = goal.session_id
                mock_row.description = goal.description
                mock_row.user_priority = goal.user_priority
                mock_row.deadline = goal.deadline
                mock_row.status = goal.status.value
                mock_row.computed_priority = goal.computed_priority
                mock_row.created_at = goal.created_at
                mock_row.updated_at = goal.updated_at
                mock_row.metadata = goal.metadata
                mock_rows.append(mock_row)
        
        mock_db_pool.acquire.return_value.__aenter__.return_value.fetch.return_value = mock_rows
        
        # Call the method
        goals = await goal_persistence.load_pending(session_id="session1")
        
        # Assertions
        assert len(goals) == 2
        assert goals[0].id == "goal-0"
        assert goals[1].id == "goal-1"
        
        # Verify the query was called correctly
        mock_db_pool.acquire.assert_called_once()
        mock_db_pool.acquire.return_value.__aenter__.return_value.fetch.assert_called_once_with(
            """
            SELECT * FROM goals 
            WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED') 
            AND session_id = $1
            """,
            "session1"
        )

    @pytest.mark.asyncio
    async def test_load_pending_no_db_pool(self):
        """Test loading pending goals when no database pool is available."""
        goal_persistence = GoalPersistence(db_pool=None)
        goals = await goal_persistence.load_pending()
        assert goals == []

    @pytest.mark.asyncio
    async def test_save_goal(self, goal_persistence, mock_db_pool, sample_goals):
        """Test saving a goal."""
        goal = sample_goals[0]
        
        # Call the method
        await goal_persistence.save(goal)
        
        # Verify the query was called correctly
        mock_db_pool.acquire.assert_called_once()
        mock_db_pool.acquire.return_value.__aenter__.return_value.execute.assert_called_once()
        
        # Check that the execute call had the right parameters
        call_args = mock_db_pool.acquire.return_value.__aenter__.return_value.execute.call_args
        assert call_args[0][0].startswith("INSERT INTO goals")
        assert "ON CONFLICT (id) DO UPDATE SET" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_save_goal_no_db_pool(self, sample_goals):
        """Test saving a goal when no database pool is available."""
        goal_persistence = GoalPersistence(db_pool=None)
        goal = sample_goals[0]
        
        # Should not raise an exception
        await goal_persistence.save(goal)
        assert True  # If we get here, no exception was raised

    @pytest.mark.asyncio
    async def test_load_task_graphs(self, goal_persistence, mock_db_pool):
        """Test loading task graphs."""
        # Mock database response
        mock_row = Mock()
        mock_row.goal_id = "goal-1"
        mock_row.graph_data = '{"nodes": [], "links": []}'
        mock_row.critical_path = ["task-1", "task-2"]
        mock_row.estimated_duration = 300
        mock_row.created_at = datetime.utcnow()
        
        mock_db_pool.acquire.return_value.__aenter__.return_value.fetch.return_value = [mock_row]
        
        # Call the method
        goal_ids = ["goal-1", "goal-2"]
        task_graphs = await goal_persistence.load_task_graphs(goal_ids)
        
        # Assertions
        assert len(task_graphs) == 1
        assert "goal-1" in task_graphs
        task_graph = task_graphs["goal-1"]
        assert task_graph.goal_id == "goal-1"
        assert task_graph.critical_path == ["task-1", "task-2"]
        assert task_graph.estimated_total_duration == 300
        
        # Verify the query was called correctly
        mock_db_pool.acquire.assert_called_once()
        mock_db_pool.acquire.return_value.__aenter__.return_value.fetch.assert_called_once_with(
            """
            SELECT * FROM task_graphs 
            WHERE goal_id IN ($1,$2)
            """,
            "goal-1", "goal-2"
        )

    @pytest.mark.asyncio
    async def test_load_task_graphs_empty_ids(self, goal_persistence, mock_db_pool):
        """Test loading task graphs with empty goal IDs list."""
        task_graphs = await goal_persistence.load_task_graphs([])
        assert task_graphs == {}
        mock_db_pool.acquire.assert_not_called()

    @pytest.mark.asyncio
    async def test_load_task_graphs_no_db_pool(self):
        """Test loading task graphs when no database pool is available."""
        goal_persistence = GoalPersistence(db_pool=None)
        task_graphs = await goal_persistence.load_task_graphs(["goal-1"])
        assert task_graphs == {}


if __name__ == "__main__":
    pytest.main([__file__])

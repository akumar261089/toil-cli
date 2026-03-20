"""Goal Persistence layer for AI OS Phase 5.

Handles loading and persisting goals and task graphs to/from the database.
"""

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import structlog

from ai_os.planning.dependency_resolver import TaskGraph
from ai_os.planning.goal_manager import Goal, GoalStatus

logger = structlog.get_logger()


class GoalPersistence:
    """Persistence layer for goals and task graphs.
    
    Handles database operations for goals and task graphs,
    providing methods to load pending goals and save goal state.
    """

    def __init__(self, db_pool: Any = None):
        """Initialize goal persistence.
        
        Args:
            db_pool: PostgreSQL asyncpg connection pool
        """
        self.db_pool = db_pool
        self.logger = logger.bind(component="goal_persistence")

    async def load_pending(self, session_id: Optional[str] = None) -> List[Goal]:
        """Load pending goals from database.
        
        Query Postgres goals table: WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED')
        Deserialize to Goal objects.
        
        Args:
            session_id: Optional session ID to filter by
            
        Returns:
            List of Goal objects
        """
        if not self.db_pool:
            self.logger.warning("No database pool available")
            return []

        try:
            async with self.db_pool.acquire() as conn:
                if session_id:
                    query = """
                        SELECT * FROM goals 
                        WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED') 
                        AND session_id = $1
                    """
                    rows = await conn.fetch(query, session_id)
                else:
                    query = """
                        SELECT * FROM goals 
                        WHERE status IN ('PENDING', 'ACTIVE', 'BLOCKED')
                    """
                    rows = await conn.fetch(query)

                goals = []
                for row in rows:
                    goal = self._row_to_goal(row)
                    goals.append(goal)
                
                self.logger.info(
                    "Loaded pending goals",
                    count=len(goals),
                    session_id=session_id
                )
                return goals

        except Exception as e:
            self.logger.error(
                "Failed to load pending goals",
                error=str(e),
                session_id=session_id
            )
            return []

    async def save(self, goal: Goal) -> None:
        """Save/upsert goal to database.
        
        Upsert to goals table on every status change.
        
        Args:
            goal: Goal object to save
        """
        if not self.db_pool:
            self.logger.warning("No database pool available")
            return

        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO goals (
                        id, user_id, session_id, description, user_priority,
                        deadline, status, computed_priority, created_at, updated_at, metadata
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    ON CONFLICT (id) DO UPDATE SET
                        user_id = EXCLUDED.user_id,
                        session_id = EXCLUDED.session_id,
                        description = EXCLUDED.description,
                        user_priority = EXCLUDED.user_priority,
                        deadline = EXCLUDED.deadline,
                        status = EXCLUDED.status,
                        computed_priority = EXCLUDED.computed_priority,
                        updated_at = EXCLUDED.updated_at,
                        metadata = EXCLUDED.metadata
                    """,
                    goal.id,
                    goal.user_id,
                    goal.session_id,
                    goal.description,
                    goal.user_priority,
                    goal.deadline,
                    goal.status.value if hasattr(goal.status, 'value') else goal.status,
                    goal.computed_priority,
                    goal.created_at,
                    goal.updated_at,
                    goal.metadata
                )
                
                self.logger.debug(
                    "Goal saved",
                    goal_id=goal.id,
                    status=goal.status.value if hasattr(goal.status, 'value') else goal.status
                )

        except Exception as e:
            self.logger.error(
                "Failed to save goal",
                error=str(e),
                goal_id=goal.id
            )

    async def load_task_graphs(self, goal_ids: List[str]) -> Dict[str, TaskGraph]:
        """Load task graphs for given goal IDs.
        
        Load in-progress TaskGraph objects for active goals.
        
        Args:
            goal_ids: List of goal IDs to load task graphs for
            
        Returns:
            Dictionary mapping goal_id to TaskGraph
        """
        if not self.db_pool or not goal_ids:
            return {}

        try:
            async with self.db_pool.acquire() as conn:
                # Use ANY to match any of the goal IDs
                placeholders = ','.join([f'${i+1}' for i in range(len(goal_ids))])
                query = f"""
                    SELECT * FROM task_graphs 
                    WHERE goal_id IN ({placeholders})
                """
                rows = await conn.fetch(query, *goal_ids)

                task_graphs = {}
                for row in rows:
                    task_graph = self._row_to_task_graph(row)
                    if task_graph:
                        task_graphs[task_graph.goal_id] = task_graph

                self.logger.info(
                    "Loaded task graphs",
                    count=len(task_graphs),
                    requested=len(goal_ids)
                )
                return task_graphs

        except Exception as e:
            self.logger.error(
                "Failed to load task graphs",
                error=str(e),
                goal_ids=goal_ids
            )
            return {}

    def _row_to_goal(self, row: Any) -> Goal:
        """Convert database row to Goal object.
        
        Args:
            row: Database row from goals table
            
        Returns:
            Goal object
        """
        return Goal(
            id=str(row['id']),
            user_id=str(row['user_id']),
            session_id=str(row['session_id']),
            description=row['description'],
            user_priority=row['user_priority'],
            deadline=row['deadline'],
            status=GoalStatus(row['status']),
            computed_priority=row['computed_priority'],
            created_at=row['created_at'],
            updated_at=row['updated_at'],
            metadata=row['metadata'] or {}
        )

    def _row_to_task_graph(self, row: Any) -> Optional[TaskGraph]:
        """Convert database row to TaskGraph object.
        
        Args:
            row: Database row from task_graphs table
            
        Returns:
            TaskGraph object or None if failed
        """
        try:
            # Deserialize graph data
            graph_data = json.loads(row['graph_data'])
            
            # Reconstruct tasks and dependencies
            # This is a simplified reconstruction - in practice, we'd need
            # to properly reconstruct Task and Dependency objects
            # For now, we'll return a basic TaskGraph structure
            
            # Note: This is a placeholder implementation
            # In a full implementation, we would properly deserialize
            # the tasks and dependencies from the graph_data
            
            task_graph = TaskGraph(
                goal_id=str(row['goal_id']),
                nodes=[],  # Would be populated from graph_da

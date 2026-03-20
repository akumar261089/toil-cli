"""Planning module for AI OS Phase 2.

Provides goal management, task decomposition, dependency resolution,
and task scheduling capabilities.
"""

from ai_os.planning.goal_manager import GoalManager, Goal, GoalStatus, ConflictReport, ConflictSeverity
from ai_os.planning.task_decomposer import TaskDecomposer, Task, TaskStatus
from ai_os.planning.dependency_resolver import DependencyResolver, TaskGraph, Dependency, DependencyType
from ai_os.planning.task_scheduler import TaskScheduler, ExecutionBatch, ExecutionSchedule

__all__ = [
    # Goal Management
    "GoalManager",
    "Goal",
    "GoalStatus",
    "ConflictReport",
    "ConflictSeverity",
    # Task Decomposition
    "TaskDecomposer",
    "Task",
    "TaskStatus",
    # Dependency Resolution
    "DependencyResolver",
    "TaskGraph",
    "Dependency",
    "DependencyType",
    # Task Scheduling
    "TaskScheduler",
    "ExecutionBatch",
    "ExecutionSchedule",
]

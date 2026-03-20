"""Plan Visualization API Routes.

Provides endpoints for plan visualization and task graph management.
"""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from ai_os.planning.dependency_resolver import DependencyResolver, TaskGraph
from ai_os.planning.task_decomposer import Task, Dependency

router = APIRouter(prefix="/plans", tags=["plans"])


# =============================================================================
# Pydantic Models
# =============================================================================

class TaskResponse(BaseModel):
    """Task response model."""
    id: str
    goal_id: str
    description: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    tool_hints: list[str]
    agent_type: Optional[str]
    estimated_duration: int
    status: str
    retry_count: int
    dependencies: list[str]
    created_at: str


class DependencyResponse(BaseModel):
    """Dependency response model."""
    from_task_id: str
    to_task_id: str
    dependency_type: str


class TaskGraphResponse(BaseModel):
    """Task graph response model."""
    goal_id: str
    nodes: list[TaskResponse]
    edges: list[DependencyResponse]
    critical_path: list[str]
    estimated_total_duration: int
    created_at: str


class ExecutionOrderResponse(BaseModel):
    """Execution order response."""
    goal_id: str
    levels: list[list[str]]
    total_tasks: int
    parallelizable_levels: int


class ValidationResultResponse(BaseModel):
    """Graph validation result."""
    is_valid: bool
    errors: list[str]


class CriticalPathResponse(BaseModel):
    """Critical path response."""
    goal_id: str
    critical_path: list[str]
    path_duration: int
    task_count: int


# =============================================================================
# Routes
# =============================================================================

@router.get(
    "/{goal_id}",
    response_model=TaskGraphResponse,
    summary="Get task graph for goal",
    description="Retrieve the complete task graph including tasks, dependencies, and critical path."
)
async def get_plan(
    goal_id: str,
    resolver: DependencyResolver = Depends()
) -> TaskGraphResponse:
    """Get task graph for a goal.

    Args:
        goal_id: Goal identifier
        resolver: Dependency resolver instance

    Returns:
        Task graph
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        return TaskGraphResponse(
            goal_id=graph.goal_id,
            nodes=[TaskResponse(**t.to_dict()) for t in graph.nodes],
            edges=[DependencyResponse(
                from_task_id=e.from_task_id,
                to_task_id=e.to_task_id,
                dependency_type=e.dependency_type.value
            ) for e in graph.edges],
            critical_path=graph.critical_path,
            estimated_total_duration=graph.estimated_total_duration,
            created_at=graph.created_at.isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get plan: {str(e)}"
        )


@router.get(
    "/{goal_id}/mermaid",
    response_model=dict[str, str],
    summary="Get Mermaid diagram",
    description="Generate a Mermaid flowchart diagram of the task graph."
)
async def get_mermaid_diagram(
    goal_id: str,
    resolver: DependencyResolver = Depends()
) -> dict[str, str]:
    """Get Mermaid diagram for a plan.

    Args:
        goal_id: Goal identifier
        resolver: Dependency resolver instance

    Returns:
        Mermaid diagram syntax
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        mermaid = resolver.to_mermaid(graph)

        return {
            "goal_id": goal_id,
            "mermaid": mermaid
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate diagram: {str(e)}"
        )


@router.get(
    "/{goal_id}/execution-order",
    response_model=ExecutionOrderResponse,
    summary="Get execution order",
    description="Get tasks organized by execution level (topological generations)."
)
async def get_execution_order(
    goal_id: str,
    resolver: DependencyResolver = Depends()
) -> ExecutionOrderResponse:
    """Get execution order for a plan.

    Args:
        goal_id: Goal identifier
        resolver: Dependency resolver instance

    Returns:
        Tasks organized by execution level
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        levels = resolver.get_execution_order(graph)

        return ExecutionOrderResponse(
            goal_id=goal_id,
            levels=levels,
            total_tasks=len(graph.nodes),
            parallelizable_levels=len(levels)
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get execution order: {str(e)}"
        )


@router.get(
    "/{goal_id}/validate",
    response_model=ValidationResultResponse,
    summary="Validate task graph",
    description="Validate the task graph for cycles and other issues."
)
async def validate_plan(
    goal_id: str,
    resolver: DependencyResolver = Depends()
) -> ValidationResultResponse:
    """Validate a task graph.

    Args:
        goal_id: Goal identifier
        resolver: Dependency resolver instance

    Returns:
        Validation result
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        is_valid, errors = resolver.validate_graph(graph)

        return ValidationResultResponse(
            is_valid=is_valid,
            errors=errors
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate plan: {str(e)}"
        )


@router.get(
    "/{goal_id}/critical-path",
    response_model=CriticalPathResponse,
    summary="Get critical path",
    description="Get the critical path through the task graph (longest duration path)."
)
async def get_critical_path(
    goal_id: str,
    resolver: DependencyResolver = Depends()
) -> CriticalPathResponse:
    """Get critical path for a plan.

    Args:
        goal_id: Goal identifier
        resolver: Dependency resolver instance

    Returns:
        Critical path details
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        # Calculate path duration
        task_map = {t.id: t for t in graph.nodes}
        path_duration = sum(
            task_map[tid].estimated_duration
            for tid in graph.critical_path
            if tid in task_map
        )

        return CriticalPathResponse(
            goal_id=goal_id,
            critical_path=graph.critical_path,
            path_duration=path_duration,
            task_count=len(graph.critical_path)
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get critical path: {str(e)}"
        )


@router.get(
    "/{goal_id}/ready-tasks",
    response_model=list[str],
    summary="Get ready tasks",
    description="Get list of tasks that are ready to execute (no incomplete dependencies)."
)
async def get_ready_tasks(
    goal_id: str,
    resolver: DependencyResolver = Depends()
) -> list[str]:
    """Get tasks that are ready to execute.

    Args:
        goal_id: Goal identifier
        resolver: Dependency resolver instance

    Returns:
        List of ready task IDs
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        ready = resolver.get_ready_tasks(graph)
        return ready

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get ready tasks: {str(e)}"
        )


@router.get(
    "/{goal_id}/dependents/{task_id}",
    response_model=list[str],
    summary="Get task dependents",
    description="Get all tasks that depend on the specified task."
)
async def get_task_dependents(
    goal_id: str,
    task_id: str,
    resolver: DependencyResolver = Depends()
) -> list[str]:
    """Get tasks that depend on a given task.

    Args:
        goal_id: Goal identifier
        task_id: Task identifier
        resolver: Dependency resolver instance

    Returns:
        List of dependent task IDs
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        dependents = resolver.get_dependents(graph, task_id)
        return dependents

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dependents: {str(e)}"
        )


@router.get(
    "/{goal_id}/dependencies/{task_id}",
    response_model=list[str],
    summary="Get task dependencies",
    description="Get all tasks that the specified task depends on."
)
async def get_task_dependencies(
    goal_id: str,
    task_id: str,
    resolver: DependencyResolver = Depends()
) -> list[str]:
    """Get tasks that a given task depends on.

    Args:
        goal_id: Goal identifier
        task_id: Task identifier
        resolver: Dependency resolver instance

    Returns:
        List of dependency task IDs
    """
    try:
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No plan found for goal {goal_id}"
            )

        dependencies = resolver.get_dependencies(graph, task_id)
        return dependencies

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dependencies: {str(e)}"
        )

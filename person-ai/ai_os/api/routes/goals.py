"""Goal Management API Routes.

Provides endpoints for goal submission, management, and monitoring.
"""

from datetime import datetime
from typing import Any, Optional, List, Dict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from ai_os.planning.goal_manager import GoalManager, Goal, GoalStatus, ConflictReport
from ai_os.core.exceptions import AIOSError

router = APIRouter(prefix="/goals", tags=["goals"])


# =============================================================================
# Pydantic Models
# =============================================================================

class SubmitGoalRequest(BaseModel):
    """Request to submit a new goal."""
    description: str = Field(..., min_length=1, max_length=10000, description="Goal description")
    user_priority: int = Field(default=5, ge=1, le=10, description="User priority (1-10)")
    deadline: Optional[datetime] = Field(None, description="Optional deadline")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class GoalResponse(BaseModel):
    """Goal response model."""
    id: str
    user_id: str
    session_id: str
    description: str
    user_priority: int
    deadline: Optional[str]
    status: str
    computed_priority: float
    created_at: str
    updated_at: str
    metadata: dict[str, Any]

    class Config:
        from_attributes = True


class ConflictResponse(BaseModel):
    """Conflict report response."""
    id: str
    goal_id: str
    conflicting_goal_ids: list[str]
    severity: str
    reason: str
    suggested_resolution: str
    detected_at: str


class SubmitGoalResponse(BaseModel):
    """Response to goal submission."""
    goal: GoalResponse
    conflict: Optional[ConflictResponse] = None


class ListGoalsResponse(BaseModel):
    """Response for listing goals."""
    goals: list[GoalResponse]
    total: int
    offset: int
    limit: int


class UpdateStatusRequest(BaseModel):
    """Request to update goal status."""
    status: str = Field(..., description="New status")
    reason: str = Field(default="", description="Reason for change")


class StatusSummaryResponse(BaseModel):
    """Goal status summary response."""
    goal_id: str
    status: str
    progress: dict[str, Any]
    computed_priority: float
    created_at: str
    updated_at: str


class ResolveConflictRequest(BaseModel):
    """Request to resolve a conflict."""
    resolution: str = Field(..., description="Resolution strategy")
    cancel_conflicting: list[str] = Field(default_factory=list, description="Goals to cancel")


# =============================================================================
# Dependencies
# =============================================================================

from fastapi import Request

async def get_goal_manager(request: Request) -> GoalManager:
    return request.app.state.goal_manager


# =============================================================================
# Routes
# =============================================================================

@router.post(
    "/submit",
    response_model=SubmitGoalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new goal",
    description="Submit a new goal for processing. Returns the created goal and any detected conflicts."
)
async def submit_goal(
    request: SubmitGoalRequest,
    user_id: str = Query(..., description="User identifier"),
    session_id: str = Query(..., description="Session identifier"),
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> SubmitGoalResponse:
    """Submit a new goal.

    Args:
        request: Goal submission request
        user_id: User identifier
        session_id: Session identifier
        goal_manager: Goal manager instance

    Returns:
        Created goal and optional conflict report
    """
    try:
        goal, conflict = await goal_manager.submit_goal(
            description=request.description,
            user_id=user_id,
            session_id=session_id,
            user_priority=request.user_priority,
            deadline=request.deadline,
            metadata=request.metadata
        )

        response = SubmitGoalResponse(
            goal=GoalResponse(**goal.to_dict()),
            conflict=ConflictResponse(**conflict.to_dict()) if conflict else None
        )

        return response

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit goal: {str(e)}"
        )


@router.get(
    "/",
    response_model=ListGoalsResponse,
    summary="List goals",
    description="List goals with optional filtering by user, status, and priority."
)
async def list_goals(
    user_id: Optional[str] = Query(None, description="Filter by user"),
    status: Optional[str] = Query(None, description="Filter by status"),
    min_priority: Optional[float] = Query(None, description="Minimum computed priority"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Result offset"),
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> ListGoalsResponse:
    """List goals with filtering.

    Args:
        user_id: Optional user filter
        status: Optional status filter
        min_priority: Optional minimum priority filter
        limit: Maximum results
        offset: Result offset
        goal_manager: Goal manager instance

    Returns:
        List of matching goals
    """
    try:
        # Parse status if provided
        status_filter = None
        if status:
            try:
                status_filter = GoalStatus(status.lower())
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status: {status}"
                )

        goals = await goal_manager.list_goals(
            user_id=user_id,
            status=status_filter,
            min_priority=min_priority,
            limit=limit,
            offset=offset
        )

        return ListGoalsResponse(
            goals=[GoalResponse(**g.to_dict()) for g in goals],
            total=len(goals),
            offset=offset,
            limit=limit
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list goals: {str(e)}"
        )


@router.get(
    "/{goal_id}",
    response_model=GoalResponse,
    summary="Get goal by ID",
    description="Retrieve a specific goal by its ID."
)
async def get_goal(
    goal_id: str,
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> GoalResponse:
    """Get a goal by ID.

    Args:
        goal_id: Goal identifier
        goal_manager: Goal manager instance

    Returns:
        Goal details
    """
    try:
        goal = await goal_manager.get_goal(goal_id)
        if not goal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Goal {goal_id} not found"
            )
        return GoalResponse(**goal.to_dict())

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get goal: {str(e)}"
        )


@router.patch(
    "/{goal_id}/status",
    response_model=GoalResponse,
    summary="Update goal status",
    description="Update the status of a goal."
)
async def update_goal_status(
    goal_id: str,
    request: UpdateStatusRequest,
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> GoalResponse:
    """Update goal status.

    Args:
        goal_id: Goal identifier
        request: Status update request
        goal_manager: Goal manager instance

    Returns:
        Updated goal
    """
    try:
        # Parse status
        try:
            new_status = GoalStatus(request.status.lower())
        except ValueError:
            valid_statuses = [s.value for s in GoalStatus]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {request.status}. Valid: {valid_statuses}"
            )

        goal = await goal_manager.update_status(
            goal_id=goal_id,
            new_status=new_status,
            reason=request.reason
        )

        if not goal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Goal {goal_id} not found"
            )

        return GoalResponse(**goal.to_dict())

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update goal status: {str(e)}"
        )


@router.post(
    "/{goal_id}/cancel",
    response_model=dict[str, Any],
    summary="Cancel a goal",
    description="Cancel a goal and cascade to all dependent tasks."
)
async def cancel_goal(
    goal_id: str,
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> dict[str, Any]:
    """Cancel a goal.

    Args:
        goal_id: Goal identifier
        goal_manager: Goal manager instance

    Returns:
        Cancellation result with affected task count
    """
    try:
        goal, affected_count = await goal_manager.cancel_goal(goal_id)

        if not goal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Goal {goal_id} not found"
            )

        return {
            "goal_id": goal_id,
            "status": "cancelled",
            "affected_tasks": affected_count
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel goal: {str(e)}"
        )


@router.get(
    "/{goal_id}/status-summary",
    response_model=StatusSummaryResponse,
    summary="Get goal status summary",
    description="Get detailed status summary including task progress."
)
async def get_status_summary(
    goal_id: str,
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> StatusSummaryResponse:
    """Get status summary for a goal.

    Args:
        goal_id: Goal identifier
        goal_manager: Goal manager instance

    Returns:
        Status summary
    """
    try:
        summary = await goal_manager.get_status_summary(goal_id)

        if "error" in summary:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=summary["error"]
            )

        return StatusSummaryResponse(**summary)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get status summary: {str(e)}"
        )


@router.post(
    "/conflicts/{conflict_id}/resolve",
    response_model=dict[str, Any],
    summary="Resolve a conflict",
    description="Resolve a goal conflict with specified resolution strategy."
)
async def resolve_conflict(
    conflict_id: str,
    request: ResolveConflictRequest,
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> dict[str, Any]:
    """Resolve a conflict.

    Args:
        conflict_id: Conflict identifier
        request: Resolution request
        goal_manager: Goal manager instance

    Returns:
        Resolution result
    """
    try:
        success = await goal_manager.resolve_conflict(
            conflict_id=conflict_id,
            resolution=request.resolution,
            cancel_conflicting=request.cancel_conflicting if request.cancel_conflicting else None
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Conflict {conflict_id} not found"
            )

        return {
            "conflict_id": conflict_id,
            "status": "resolved",
            "resolution": request.resolution
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to resolve conflict: {str(e)}"
        )


@router.get(
    "/next/priority",
    response_model=Optional[GoalResponse],
    summary="Get next priority goal",
    description="Get the highest priority pending goal from the queue."
)
async def get_next_goal(
    goal_manager: GoalManager = Depends(get_goal_manager)
) -> Optional[GoalResponse]:
    """Get the next goal from the priority queue.

    Args:
        goal_manager: Goal manager instance

    Returns:
        Highest priority pending goal, or None if queue is empty
    """
    try:
        goal = await goal_manager.get_next_goal()
        if goal:
            return GoalResponse(**goal.to_dict())
        return None

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get next goal: {str(e)}"
        )


# =============================================================================
# Performance Reports Endpoints
# =============================================================================

@router.get(
    "/perf/reports",
    response_model=List[Dict[str, Any]],
    summary="Get performance reports",
    description="Get performance reports for goal analysis and self-improvement."
)
async def get_performance_reports(
    goal_id: Optional[str] = Query(None, description="Filter by goal ID"),
    since: Optional[datetime] = Query(None, description="Filter reports created after this date"),
    outcome: Optional[str] = Query(None, description="Filter by goal outcome (SUCCESS, FAILED, etc.)"),
    goal_manager: GoalManager = Depends(get_goal_manager),
    # In a real implementation, we would inject the perf_analyzer or event_loop to access the perf_reports table
) -> List[Dict[str, Any]]:
    """Get performance reports with optional filtering.
    
    Args:
        goal_id: Optional goal ID to filter by
        since: Optional datetime to filter reports created after
        outcome: Optional goal outcome to filter by
        goal_manager: Goal manager instance (for dependency injection)
        
    Returns:
        List of performance report dictionaries
    """
    # This is a placeholder implementation
    # In a real implementation, we would query the perf_reports table
    # through the event_loop or a dedicated service
    
    # For now, return empty list
    return []


# =============================================================================
# Conflict Review Endpoints
# =============================================================================

@router.get(
    "/conflicts",
    response_model=List[Dict[str, Any]],
    summary="Get knowledge conflicts",
    description="Get conflicting facts detected during knowledge update process for human review."
)
async def get_knowledge_conflicts(
    since: Optional[datetime] = Query(None, description="Filter conflicts detected after this date"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of conflicts to return"),
    # In a real implementation, we would inject the knowledge_updater or event_loop to access conflicts
) -> List[Dict[str, Any]]:
    """Get knowledge conflicts for human review.
    
    Args:
        since: Optional datetime to filter conflicts detected after
        limit: Maximum number of conflicts to return
        
    Returns:
        List of conflict dictionaries
    """
    # This is a placeholder implementation
    # In a real implementation, we would query the conflicts table or knowledge graph
    # through the event_loop or a dedicated service
    
    # For now, return empty list
    return []


@router.post(
    "/conflicts/{conflict_id}/resolve",
    response_model=Dict[str, Any],
    summary="Resolve knowledge conflict",
    description="Resolve a conflicting fact by choosing which version to keep or providing a resolution."
)
async def resolve_knowledge_conflict(
    conflict_id: str,
    resolution: str = Query(..., description="Resolution strategy or chosen fact ID"),
    reason: Optional[str] = Query(None, description="Optional reason for the resolution"),
    # In a real implementation, we would inject the knowledge_updater or event_loop
) -> Dict[str, Any]:
    """Resolve a knowledge conflict.
    
    Args:
        conflict_id: ID of the conflict to resolve
        resolution: Resolution strategy or chosen fact ID
        reason: Optional reason for the resolution
        
    Returns:
        Resolution result
    """
    # This is a placeholder implementation
    # In a real implementation, we would:
    # 1. Look up the conflict by ID
    # 2. Apply the resolution (keep one fact, merge, or create new fact)
    # 3. Update the knowledge graph and vector memory accordingly
    # 4. Mark the conflict as resolved
    
    return {
        "conflict_id": conflict_id,
        "status": "resolved",
        "resolution": resolution,
        "reason": reason or "No reason provided",
        "resolved_at": datetime.utcnow().isoformat()
    }


# =============================================================================
# Weekly Summarization and Self-Reflection Endpoints
# =============================================================================

@router.get(
    "/reflection/latest",
    response_model=Dict[str, Any],
    summary="Get latest self-reflection report",
    description="Get the most recent weekly self-reflection and meta-analysis report."
)
async def get_latest_reflection(
    # In a real implementation, we would inject the reflection system
) -> Dict[str, Any]:
    """Get the latest self-reflection report.
    
    Returns:
        Latest reflection report dictionary
    """
    # Placeholder implementation
    return {
        "report_id": "placeholder",
        "generated_at": datetime.utcnow().isoformat(),
        "summary": {
            "goals_submitted": 0,
            "goals_completed": 0,
            "goals_failed": 0,
            "success_rate": 0.0
        },
        "reflection": {
            "systemic_issues": [],
            "proposed_new_skills": [],
            "principle_updates": [],
            "new_tools_proposed": [],
            "overall_assessment": "System operating normally",
            "confidence": 0.8
        }
    }


@router.get(
    "/reflection/history",
    response_model=List[Dict[str, Any]],
    summary="Get self-reflection history",
    description="Get historical weekly self-reflection and meta-analysis reports."
)
async def get_reflection_history(
    limit: int = Query(12, ge=1, le=52, description="Number of weeks to return (max 1 year)"),
    # In a real implementation, we would inject the reflection system
) -> List[Dict[str, Any]]:
    """Get historical self-reflection reports.
    
    Args:
        limit: Number of recent weeks to return
        
    Returns:
        List of historical reflection reports
    """
    # Placeholder implementation
    return []


@router.post(
    "/reflection/trigger",
    response_model=Dict[str, Any],
    summary="Trigger self-reflection cycle",
    description="Manually trigger a self-reflection cycle (normally runs weekly)."
)
async def trigger_self_reflection(
    # In a real implementation, we would inject the reflection system
) -> Dict[str, Any]:
    """Manually trigger a self-reflection cycle.
    
    Returns:
        Trigger result
    """
    # Placeholder implementation
    return {
        "status": "triggered",
        "message": "Self-reflection cycle triggered",
        "timestamp": datetime.utcnow().isoformat()
    }

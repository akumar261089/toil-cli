"""API Routes for AI OS Phase 2.

This module contains all API route handlers for the cognitive brain system.
"""

from ai_os.api.routes.goals import router as goals_router
from ai_os.api.routes.plans import router as plans_router
from ai_os.api.routes.reasoning import router as reasoning_router
from ai_os.api.routes.schedule import router as schedule_router

__all__ = ["goals_router", "plans_router", "reasoning_router", "schedule_router"]

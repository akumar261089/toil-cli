"""API Gateway with session management.

FastAPI-based API with:
- Session lifecycle management
- Authentication and authorization
- Request validation
- Streaming responses
- Health checks and metrics
"""

import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional

import redis.asyncio as redis
import structlog
from fastapi import FastAPI, HTTPException, Request, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

from ai_os.core.exceptions import (
    AIOSError,
    SessionNotFoundError,
    SessionExpiredError,
    MaxConcurrentTasksError,
    BudgetExceededError,
    HarmfulActionError,
    ApprovalRequiredError
)
from ai_os.core.context import set_current_context, clear_context, RequestContext
from ai_os.observability.metrics import (
    REQUEST_COUNT,
    REQUEST_DURATION,
    ACTIVE_SESSIONS,
    get_metrics
)
from ai_os.memory.working import Tier1Memory

logger = structlog.get_logger()


# =============================================================================
# Pydantic Models
# =============================================================================

class CreateSessionRequest(BaseModel):
    """Request to create a new session."""
    max_cost_usd: float = Field(default=10.0, gt=0)
    max_concurrent_tasks: int = Field(default=5, ge=1, le=20)
    ttl_seconds: int = Field(default=3600, ge=60)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SessionResponse(BaseModel):
    """Session response."""
    session_id: str
    created_at: str
    expires_at: str
    status: str
    cost_usd: float
    task_count: int


class GenerateRequest(BaseModel):
    """Text generation request."""
    messages: list[dict[str, str]]
    system_prompt: Optional[str] = None
    max_tokens: int = Field(default=1024, ge=1, le=8192)
    temperature: float = Field(default=0.7, ge=0, le=2)
    stream: bool = False


class ToolCallRequest(BaseModel):
    """Tool execution request."""
    tool_name: str
    parameters: dict[str, Any]
    require_approval: bool = False


class ApprovalRequest(BaseModel):
    """Human approval request."""
    approved: bool
    reason: Optional[str] = None


class MemoryWriteRequest(BaseModel):
    """Memory write request."""
    namespace: str
    key: str
    value: Any
    ttl: Optional[int] = None


class MemoryReadRequest(BaseModel):
    """Memory read request."""
    namespace: str
    key: str


# =============================================================================
# Session Manager
# =============================================================================

class Session:
    """Session state."""

    def __init__(
        self,
        session_id: str,
        max_cost_usd: float = 10.0,
        max_concurrent_tasks: int = 5,
        ttl_seconds: int = 3600
    ):
        self.session_id = session_id
        self.max_cost_usd = max_cost_usd
        self.max_concurrent_tasks = max_concurrent_tasks
        self.ttl_seconds = ttl_seconds
        self.created_at = time.time()
        self.expires_at = self.created_at + ttl_seconds
        self.cost_usd = 0.0
        self.active_tasks = 0
        self.completed_tasks = 0
        self.status = "active"

    def is_expired(self) -> bool:
        """Check if session has expired."""
        return time.time() > self.expires_at or self.status != "active"

    def can_add_task(self) -> bool:
        """Check if can add another task."""
        return self.active_tasks < self.max_concurrent_tasks

    def add_task(self) -> None:
        """Add a task to the session."""
        self.active_tasks += 1

    def complete_task(self, cost: float = 0.0) -> None:
        """Complete a task."""
        self.active_tasks -= 1
        self.completed_tasks += 1
        self.cost_usd += cost

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        from datetime import datetime
        return {
            "session_id": self.session_id,
            "created_at": datetime.fromtimestamp(self.created_at).isoformat(),
            "expires_at": datetime.fromtimestamp(self.expires_at).isoformat(),
            "status": self.status,
            "cost_usd": self.cost_usd,
            "task_count": self.active_tasks + self.completed_tasks,
            "active_tasks": self.active_tasks,
            "max_cost_usd": self.max_cost_usd,
            "max_concurrent_tasks": self.max_concurrent_tasks
        }


class SessionManager:
    """Manages session lifecycle."""

    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.sessions: dict[str, Session] = {}
        self.redis = redis_client

    def create_session(
        self,
        max_cost_usd: float = 10.0,
        max_concurrent_tasks: int = 5,
        ttl_seconds: int = 3600
    ) -> Session:
        """Create a new session."""
        session_id = str(uuid.uuid4())
        session = Session(
            session_id=session_id,
            max_cost_usd=max_cost_usd,
            max_concurrent_tasks=max_concurrent_tasks,
            ttl_seconds=ttl_seconds
        )
        self.sessions[session_id] = session
        ACTIVE_SESSIONS.set(len(self.sessions))
        logger.info("Session created", session_id=session_id)
        return session

    def get_session(self, session_id: str) -> Session:
        """Get session by ID."""
        session = self.sessions.get(session_id)
        if not session:
            raise SessionNotFoundError(session_id)
        if session.is_expired():
            raise SessionExpiredError(session_id, session.expires_at)
        return session

    def close_session(self, session_id: str) -> None:
        """Close a session."""
        session = self.sessions.get(session_id)
        if session:
            session.status = "closed"
            logger.info("Session closed", session_id=session_id)

    def cleanup_expired(self) -> int:
        """Remove expired sessions."""
        expired = [
            sid for sid, s in self.sessions.items()
            if s.is_expired()
        ]
        for sid in expired:
            del self.sessions[sid]
        ACTIVE_SESSIONS.set(len(self.sessions))
        return len(expired)


# =============================================================================
# Middleware
# =============================================================================

class LoggingMiddleware(BaseHTTPMiddleware):
    """Request logging middleware."""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        # Add request context
        request_id = str(uuid.uuid4())
        context = RequestContext(
            request_id=request_id,
            session_id=request.headers.get("X-Session-ID", "anonymous"),
            agent_id=request.headers.get("X-Agent-ID", "anonymous")
        )
        set_current_context(context)

        try:
            response = await call_next(request)

            duration = time.time() - start_time
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.url.path,
                status_code=response.status_code
            ).inc()

            logger.info(
                "Request completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration * 1000
            )

            return response

        except Exception as e:
            logger.error(
                "Request failed",
                method=request.method,
                path=request.url.path,
                error=str(e)
            )
            raise

        finally:
            clear_context()


# =============================================================================
# API Factory
# =============================================================================

def create_api(
    session_manager: Optional[SessionManager] = None,
    model_router: Optional[Any] = None,
    tool_executor: Optional[Any] = None,
    harm_classifier: Optional[Any] = None,
    memory: Optional[Tier1Memory] = None
) -> FastAPI:
    """Create FastAPI application.

    Args:
        session_manager: Session manager instance
        model_router: Model router instance
        tool_executor: Tool executor instance
        harm_classifier: Harm classifier instance
        memory: Tier 1 memory instance

    Returns:
        Configured FastAPI app
    """
    app = FastAPI(
        title="AI OS API",
        description="Cognitive AI Operating System API",
        version="0.1.0"
    )

    # Add middleware
    app.add_middleware(LoggingMiddleware)

    # Store dependencies
    app.state.session_manager = session_manager or SessionManager()
    app.state.model_router = model_router
    app.state.tool_executor = tool_executor
    app.state.harm_classifier = harm_classifier
    app.state.memory = memory

    # =============================================================================
    # Health & Metrics
    # =============================================================================

    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "version": "0.1.0",
            "components": {
                "session_manager": app.state.session_manager is not None,
                "model_router": app.state.model_router is not None,
                "tool_executor": app.state.tool_executor is not None,
                "harm_classifier": app.state.harm_classifier is not None,
                "memory": app.state.memory is not None
            }
        }

    @app.get("/metrics")
    async def metrics():
        """Prometheus metrics endpoint."""
        from starlette.responses import Response
        data, content_type = get_metrics()
        return Response(content=data, media_type=content_type)

    # =============================================================================
    # Session Management
    # =============================================================================

    @app.post("/sessions", response_model=SessionResponse)
    async def create_session(req: CreateSessionRequest):
        """Create a new session."""
        session = app.state.session_manager.create_session(
            max_cost_usd=req.max_cost_usd,
            max_concurrent_tasks=req.max_concurrent_tasks,
            ttl_seconds=req.ttl_seconds
        )
        return SessionResponse(**session.to_dict())

    @app.get("/sessions/{session_id}", response_model=SessionResponse)
    async def get_session(session_id: str):
        """Get session details."""
        try:
            session = app.state.session_manager.get_session(session_id)
            return SessionResponse(**session.to_dict())
        except SessionNotFoundError:
            raise HTTPException(status_code=404, detail="Session not found")
        except SessionExpiredError:
            raise HTTPException(status_code=410, detail="Session expired")

    @app.delete("/sessions/{session_id}")
    async def close_session(session_id: str):
        """Close a session."""
        app.state.session_manager.close_session(session_id)
        return {"status": "closed", "session_id": session_id}

    # =============================================================================
    # Generation
    # =============================================================================

    @app.post("/sessions/{session_id}/generate")
    async def generate(session_id: str, req: GenerateRequest):
        """Generate text."""
        if not app.state.model_router:
            raise HTTPException(status_code=503, detail="Model router not available")

        try:
            session = app.state.session_manager.get_session(session_id)
        except SessionNotFoundError:
            raise HTTPException(status_code=404, detail="Session not found")
        except SessionExpiredError:
            raise HTTPException(status_code=410, detail="Session expired")

        if not session.can_add_task():
            raise HTTPException(
                status_code=429,
                detail=f"Max concurrent tasks ({session.max_concurrent_tasks}) reached"
            )

        session.add_task()

        try:
            from ai_os.models.router import GenerationRequest

            gen_req = GenerationRequest(
                messages=req.messages,
                system_prompt=req.system_prompt,
                max_tokens=req.max_tokens,
                temperature=req.temperature,
                stream=req.stream
            )

            if req.stream:
                async def stream_generator():
                    try:
                        async for chunk in app.state.model_router.generate_stream(
                            gen_req,
                            session_id=session_id
                        ):
                            yield f"data: {chunk}\\n\\n"
                        yield "data: [DONE]\\n\\n"
                    finally:
                        session.complete_task()

                return StreamingResponse(
                    stream_generator(),
                    media_type="text/event-stream"
                )
            else:
                response = await app.state.model_router.generate(
                    gen_req,
                    session_id=session_id
                )
                session.complete_task(response.input_tokens + response.output_tokens * 0.0001)

                return {
                    "content": response.content,
                    "input_tokens": response.input_tokens,
                    "output_tokens": response.output_tokens,
                    "model": response.model,
                    "finish_reason": response.finish_reason
                }

        except BudgetExceededError as e:
            raise HTTPException(status_code=429, detail=str(e))
        except Exception as e:
            session.complete_task()
            raise HTTPException(status_code=500, detail=str(e))

    # =============================================================================
    # Tool Execution
    # =============================================================================

    @app.post("/sessions/{session_id}/tools/{tool_name}")
    async def execute_tool(session_id: str, tool_name: str, req: ToolCallRequest):
        """Execute a tool."""
        if not app.state.tool_executor:
            raise HTTPException(status_code=503, detail="Tool executor not available")

        try:
            session = app.state.session_manager.get_session(session_id)
        except SessionNotFoundError:
            raise HTTPException(status_code=404, detail="Session not found")
        except SessionExpiredError:
            raise HTTPException(status_code=410, detail="Session expired")

        try:
            result = await app.state.tool_executor.execute(
                tool_name=tool_name,
                agent_id=req.parameters.get("agent_id", "anonymous"),
                session_id=session_id,
                **req.parameters
            )

            return result.to_dict()

        except HarmfulActionError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except ApprovalRequiredError as e:
            return {
                "status": "approval_required",
                "approval_id": e.approval_id,
                "reason": e.message
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/tools")
    async def list_tools():
        """List available tools."""
        if not app.state.tool_executor:
            return []
        return app.state.tool_executor.get_tool_schemas()

    # =============================================================================
    # Memory
    # =============================================================================

    @app.post("/sessions/{session_id}/memory")
    async def write_memory(session_id: str, req: MemoryWriteRequest):
        """Write to session memory."""
        if not app.state.memory:
            raise HTTPException(status_code=503, detail="Memory not available")

        try:
            await app.state.memory.set(
                session_id=session_id,
                namespace=req.namespace,
                key=req.key,
                value=req.value,
                ttl=req.ttl
            )
            return {"status": "ok"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/sessions/{session_id}/memory/{namespace}/{key}")
    async def read_memory(session_id: str, namespace: str, key: str):
        """Read from session memory."""
        if not app.state.memory:
            raise HTTPException(status_code=503, detail="Memory not available")

        try:
            value = await app.state.memory.get(
                session_id=session_id,
                namespace=namespace,
                key=key
            )
            if value is None:
                raise HTTPException(status_code=404, detail="Key not found")
            return {"value": value}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # =============================================================================
    # Safety
    # =============================================================================

    @app.get("/safety/pending-approvals")
    async def get_pending_approvals():
        """Get pending approval requests."""
        if not app.state.harm_classifier:
            return []
        return app.state.harm_classifier.get_pending_approvals()

    @app.post("/safety/approvals/{approval_id}")
    async def resolve_approval(approval_id: str, req: ApprovalRequest):
        """Approve or deny a pending action."""
        if not app.state.harm_classifier:
            raise HTTPException(status_code=503, detail="Safety classifier not available")

        if req.approved:
            app.state.harm_classifier.approve_action(approval_id, "human")
            return {"status": "approved"}
        else:
            app.state.harm_classifier.deny_action(
                approval_id,
                "human",
                req.reason or "Denied by human"
            )
            return {"status": "denied"}

    # =============================================================================
    # Error Handlers
    # =============================================================================

    @app.exception_handler(AIOSError)
    async def ai_os_error_handler(request: Request, exc: AIOSError):
        """Handle AI OS errors."""
        return JSONResponse(
            status_code=400,
            content=exc.to_dict()
        )

    return app

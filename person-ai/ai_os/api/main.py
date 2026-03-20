"""Main API Application for AI OS Phase 2.

FastAPI application with all Phase 2 routes registered:
- Session management (from gateway)
- Goal management
- Plan visualization
- Reasoning traces
- Schedule management
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Any

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ai_os.api.gateway import create_api, SessionManager
from ai_os.api.routes import goals_router, plans_router, reasoning_router, schedule_router
from ai_os.cognitive.identity_engine import IdentityEngine
from ai_os.cognitive.principles_engine import PrinciplesEngine
from ai_os.cognitive.reasoning_engine import ReasoningEngine
from ai_os.cognitive.strategies.chain_of_thought import ChainOfThoughtStrategy
from ai_os.cognitive.strategies.tree_of_thoughts import TreeOfThoughtsStrategy
from ai_os.cognitive.strategies.react import ReActStrategy
from ai_os.planning.goal_manager import GoalManager
from ai_os.planning.task_decomposer import TaskDecomposer
from ai_os.planning.dependency_resolver import DependencyResolver
from ai_os.planning.task_scheduler import TaskScheduler
from ai_os.models.router import ModelRouter
from ai_os.memory.working import Tier1Memory
from ai_os.tools.executor import ToolExecutor
from ai_os.safety.harm_classifier import HarmClassifier

logger = structlog.get_logger()


class CognitiveSystem:
    """Container for all cognitive system components."""

    def __init__(self):
        self.identity_engine: IdentityEngine | None = None
        self.principles_engine: PrinciplesEngine | None = None
        self.reasoning_engine: ReasoningEngine | None = None
        self.goal_manager: GoalManager | None = None
        self.task_decomposer: TaskDecomposer | None = None
        self.dependency_resolver: DependencyResolver | None = None
        self.task_scheduler: TaskScheduler | None = None
        self.model_router: ModelRouter | None = None
        self.memory: Tier1Memory | None = None
        self.tool_executor: ToolExecutor | None = None
        self.harm_classifier: HarmClassifier | None = None

    async def initialize(self) -> None:
        """Initialize all cognitive components."""
        logger.info("Initializing cognitive system...")

        # Initialize core cognitive engines
        self.identity_engine = IdentityEngine()
        self.principles_engine = PrinciplesEngine()

        # Initialize model router (would connect to actual LLM in production)
        self.model_router = ModelRouter(configs=[])

        # Initialize reasoning engine with strategies
        self.reasoning_engine = ReasoningEngine(model_router=self.model_router)
        self.reasoning_engine.register_strategy(ChainOfThoughtStrategy(self.model_router))
        self.reasoning_engine.register_strategy(TreeOfThoughtsStrategy(self.model_router))
        self.reasoning_engine.register_strategy(ReActStrategy(self.model_router))

        # Initialize planning components
        self.goal_manager = GoalManager(model_router=self.model_router)
        self.task_decomposer = TaskDecomposer(model_router=self.model_router)
        self.dependency_resolver = DependencyResolver()
        self.task_scheduler = TaskScheduler()

        # Initialize other components
        # Create a mock Redis client for file-only mode
        class MockRedis:
            def __init__(self):
                self.data = {}
                self.ttls = {}

            async def get(self, key):
                return self.data.get(key)

            async def setex(self, key, ttl, value):
                self.data[key] = value
                self.ttls[key] = ttl

            async def delete(self, key):
                if key in self.data:
                    del self.data[key]
                    if key in self.ttls:
                        del self.ttls[key]
                    return 1
                return 0

            async def keys(self, pattern):
                if pattern.endswith('*'):
                    prefix = pattern[:-1]
                    return [k for k in self.data if k.startswith(prefix)]
                else:
                    return [k for k in self.data if k == pattern]

            async def ttl(self, key):
                return self.ttls.get(key, -2)  # -2 means key does not exist

            async def expire(self, key, ttl):
                if key in self.data:
                    self.ttls[key] = ttl
                    return 1
                return 0

        self.memory = Tier1Memory(redis_client=MockRedis())
        self.tool_executor = ToolExecutor()
        self.harm_classifier = HarmClassifier()

        logger.info("Cognitive system initialized successfully")

    async def shutdown(self) -> None:
        """Shutdown all cognitive components."""
        logger.info("Shutting down cognitive system...")
        # Cleanup would go here
        logger.info("Cognitive system shutdown complete")


# Global cognitive system instance
cognitive_system = CognitiveSystem()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    await cognitive_system.initialize()
    yield
    # Shutdown
    await cognitive_system.shutdown()


def create_main_app() -> FastAPI:
    """Create the main FastAPI application with all Phase 2 components.

    Returns:
        Configured FastAPI application
    """
    # Create base API from Phase 1
    session_manager = SessionManager()

    app = create_api(
        session_manager=session_manager,
        model_router=None,  # Will be set after initialization
        tool_executor=None,
        harm_classifier=None,
        memory=None
    )

    # Update lifespan
    app.router.lifespan_context = lifespan

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include Phase 2 routers
    app.include_router(goals_router, prefix="/api/v1")
    app.include_router(plans_router, prefix="/api/v1")
    app.include_router(reasoning_router, prefix="/api/v1")
    app.include_router(schedule_router, prefix="/api/v1")

    # Store cognitive system in app state
    @app.on_event("startup")
    async def set_cognitive_system():
        app.state.cognitive_system = cognitive_system
        app.state.goal_manager = cognitive_system.goal_manager
        app.state.reasoning_engine = cognitive_system.reasoning_engine
        app.state.task_scheduler = cognitive_system.task_scheduler
        app.state.dependency_resolver = cognitive_system.dependency_resolver

    # =============================================================================
    # Additional Phase 2 Endpoints
    # =============================================================================

    @app.get("/api/v1/system/identity")
    async def get_system_identity():
        """Get current system identity."""
        if not cognitive_system.identity_engine:
            return {"error": "Identity engine not initialized"}
        return cognitive_system.identity_engine.get_identity_summary()

    @app.get("/api/v1/system/principles")
    async def get_system_principles():
        """Get loaded principles."""
        if not cognitive_system.principles_engine:
            return {"error": "Principles engine not initialized"}
        return cognitive_system.principles_engine.get_summary()

    @app.get("/api/v1/system/status")
    async def get_system_status():
        """Get overall system status."""
        return {
            "status": "healthy",
            "phase": "2",
            "components": {
                "identity_engine": cognitive_system.identity_engine is not None,
                "principles_engine": cognitive_system.principles_engine is not None,
                "reasoning_engine": cognitive_system.reasoning_engine is not None,
                "goal_manager": cognitive_system.goal_manager is not None,
                "task_decomposer": cognitive_system.task_decomposer is not None,
                "dependency_resolver": cognitive_system.dependency_resolver is not None,
                "task_scheduler": cognitive_system.task_scheduler is not None,
            }
        }

    @app.post("/api/v1/system/reload-identity")
    async def reload_identity():
        """Reload system identity from configuration."""
        if not cognitive_system.identity_engine:
            return {"error": "Identity engine not initialized"}
        cognitive_system.identity_engine.reload()
        return {"status": "reloaded"}

    logger.info("Main API application created with Phase 2 components")
    return app


# Create the application instance
app = create_main_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

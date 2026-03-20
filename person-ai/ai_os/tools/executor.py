"""Tool executor with safety integration.

Executes tools with pre-execution safety checks, timeout handling,
and comprehensive logging.
"""

import asyncio
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import structlog

from ai_os.core.exceptions import (
    HarmfulActionError,
    PermissionDeniedError,
    ToolNotFoundError,
    ToolTimeoutError,
    ToolValidationError,
    ApprovalRequiredError
)
from ai_os.core.context import get_current_context
from ai_os.observability.metrics import TOOL_EXECUTIONS, TOOL_DURATION, timed
from ai_os.safety.harm_classifier import HarmClassifier, ActionProposal

logger = structlog.get_logger()


@dataclass
class ToolResult:
    """Result of tool execution.

    Attributes:
        success: Whether execution succeeded
        output: Output from the tool (stdout or result)
        error: Error message if failed
        exit_code: Exit code for shell commands
        duration_ms: Execution duration in milliseconds
    """
    success: bool
    output: str = ""
    error: str = ""
    exit_code: int = 0
    duration_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "exit_code": self.exit_code,
            "duration_ms": self.duration_ms
        }


@dataclass
class ToolSchema:
    """Schema for tool input validation.

    Attributes:
        name: Tool name
        description: Tool description
        parameters: JSON Schema for parameters
        required_scope: Permission scope required
    """
    name: str
    description: str
    parameters: dict[str, Any]
    required_scope: str = "default"


class Tool(ABC):
    """Abstract base class for tools."""

    def __init__(self, name: str, description: str, required_scope: str = "default"):
        self.name = name
        self.description = description
        self.required_scope = required_scope
        self.logger = logger.bind(tool=name)

    @abstractmethod
    async def execute(self, *args, **kwargs) -> ToolResult:
        """Execute the tool with given parameters."""
        pass

    def get_schema(self) -> ToolSchema:
        """Get tool schema for validation."""
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={},  # Override in subclasses
            required_scope=self.required_scope
        )

    def validate_input(self, **kwargs) -> list[str]:
        """Validate input parameters.

        Returns:
            List of validation errors (empty if valid)
        """
        return []


class BashTool(Tool):
    """Execute bash commands."""

    def __init__(self):
        super().__init__(
            name="bash",
            description="Execute bash commands",
            required_scope="shell"
        )
        self.timeout_seconds = 30.0

    async def execute(
        self,
        command: str,
        timeout: Optional[float] = None,
        **kwargs
    ) -> ToolResult:
        """Execute bash command.

        Args:
            command: Command to execute
            timeout: Optional timeout override

        Returns:
            ToolResult with stdout/stderr
        """
        effective_timeout = timeout or self.timeout_seconds
        start_time = time.time()

        try:
            # Create subprocess
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=effective_timeout
                )

                duration_ms = (time.time() - start_time) * 1000

                return ToolResult(
                    success=process.returncode == 0,
                    output=stdout.decode('utf-8', errors='replace'),
                    error=stderr.decode('utf-8', errors='replace'),
                    exit_code=process.returncode or 0,
                    duration_ms=duration_ms
                )

            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                raise ToolTimeoutError("bash", effective_timeout)

        except ToolTimeoutError:
            raise
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Command to execute"
                    },
                    "timeout": {
                        "type": "number",
                        "description": "Timeout in seconds"
                    }
                },
                "required": ["command"]
            },
            required_scope=self.required_scope
        )

    def validate_input(self, **kwargs) -> list[str]:
        errors = []
        if "command" not in kwargs:
            errors.append("'command' is required")
        elif not isinstance(kwargs["command"], str):
            errors.append("'command' must be a string")
        return errors


class FileReadTool(Tool):
    """Read file contents."""

    def __init__(self, allowed_paths: Optional[list[str]] = None):
        super().__init__(
            name="file_read",
            description="Read file contents",
            required_scope="file_read"
        )
        self.allowed_paths = allowed_paths or []

    async def execute(
        self,
        path: str,
        limit: Optional[int] = None,
        offset: int = 0,
        **kwargs
    ) -> ToolResult:
        """Read file contents.

        Args:
            path: File path
            limit: Optional line limit
            offset: Line offset to start from

        Returns:
            ToolResult with file content
        """
        import aiofiles

        start_time = time.time()

        try:
            # Validate path
            if not self._is_path_allowed(path):
                return ToolResult(
                    success=False,
                    error=f"Path not allowed: {path}"
                )

            async with aiofiles.open(path, 'r', encoding='utf-8', errors='replace') as f:
                if offset > 0:
                    for _ in range(offset):
                        await f.readline()

                if limit:
                    lines = []
                    for _ in range(limit):
                        line = await f.readline()
                        if not line:
                            break
                        lines.append(line)
                    content = ''.join(lines)
                else:
                    content = await f.read()

            duration_ms = (time.time() - start_time) * 1000

            return ToolResult(
                success=True,
                output=content,
                duration_ms=duration_ms
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )

    def _is_path_allowed(self, path: str) -> bool:
        """Check if path is in allowed paths."""
        if not self.allowed_paths:
            return True
        # Simple check - expand in production
        return any(str(p) in path for p in self.allowed_paths)

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "limit": {"type": "integer"},
                    "offset": {"type": "integer"}
                },
                "required": ["path"]
            },
            required_scope=self.required_scope
        )


class FileWriteTool(Tool):
    """Write file contents."""

    def __init__(self, allowed_paths: Optional[list[str]] = None):
        super().__init__(
            name="file_write",
            description="Write file contents",
            required_scope="file_write"
        )
        self.allowed_paths = allowed_paths or []

    async def execute(
        self,
        path: str,
        content: str,
        append: bool = False,
        **kwargs
    ) -> ToolResult:
        """Write file contents.

        Args:
            path: File path
            content: Content to write
            append: Whether to append

        Returns:
            ToolResult
        """
        import aiofiles

        start_time = time.time()

        try:
            if not self._is_path_allowed(path):
                return ToolResult(
                    success=False,
                    error=f"Path not allowed: {path}"
                )

            mode = 'a' if append else 'w'
            async with aiofiles.open(path, mode, encoding='utf-8') as f:
                await f.write(content)

            duration_ms = (time.time() - start_time) * 1000

            return ToolResult(
                success=True,
                output=f"Written to {path}",
                duration_ms=duration_ms
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )

    def _is_path_allowed(self, path: str) -> bool:
        """Check if path is in allowed paths."""
        if not self.allowed_paths:
            return True
        return any(str(p) in path for p in self.allowed_paths)

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                    "append": {"type": "boolean"}
                },
                "required": ["path", "content"]
            },
            required_scope=self.required_scope
        )


class PythonTool(Tool):
    """Execute Python code."""

    def __init__(self):
        super().__init__(
            name="python",
            description="Execute Python code",
            required_scope="python"
        )
        self.timeout_seconds = 30.0

    async def execute(
        self,
        code: str,
        timeout: Optional[float] = None,
        **kwargs
    ) -> ToolResult:
        """Execute Python code.

        Args:
            code: Python code to execute
            timeout: Optional timeout override

        Returns:
            ToolResult with execution output
        """
        import io
        import sys
        import contextlib

        effective_timeout = timeout or self.timeout_seconds
        start_time = time.time()

        # Create isolated namespace
        namespace = {
            "__builtins__": __builtins__,
            "print": print,
        }

        stdout = io.StringIO()
        stderr = io.StringIO()

        try:
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                # Compile and execute with timeout
                compiled = compile(code, "<string>", "exec")

                # Run in thread pool to allow timeout
                loop = asyncio.get_event_loop()
                await asyncio.wait_for(
                    loop.run_in_executor(None, lambda: exec(compiled, namespace)),
                    timeout=effective_timeout
                )

            duration_ms = (time.time() - start_time) * 1000

            return ToolResult(
                success=True,
                output=stdout.getvalue(),
                error=stderr.getvalue(),
                duration_ms=duration_ms
            )

        except asyncio.TimeoutError:
            raise ToolTimeoutError("python", effective_timeout)
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=f"{type(e).__name__}: {str(e)}",
                duration_ms=duration_ms
            )

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "timeout": {"type": "number"}
                },
                "required": ["code"]
            },
            required_scope=self.required_scope
        )

    def validate_input(self, **kwargs) -> list[str]:
        errors = []
        if "code" not in kwargs:
            errors.append("'code' is required")
        return errors


class ToolExecutor:
    """Tool executor with safety and permission checks.

    Manages tool registration, permission validation, and execution
    with comprehensive logging and metrics.
    """

    def __init__(
        self,
        harm_classifier: Optional[HarmClassifier] = None,
        default_timeout: float = 30.0
    ):
        """Initialize tool executor.

        Args:
            harm_classifier: Optional safety classifier
            default_timeout: Default execution timeout
        """
        self.tools: dict[str, Tool] = {}
        self.harm_classifier = harm_classifier
        self.default_timeout = default_timeout
        self.agent_permissions: dict[str, set[str]] = {}

        # Register built-in tools
        self._register_builtin_tools()

        logger.info("Tool executor initialized", tool_count=len(self.tools))

    def _register_builtin_tools(self) -> None:
        """Register built-in tools."""
        self.register(BashTool())
        self.register(FileReadTool())
        self.register(FileWriteTool())
        self.register(PythonTool())
        # Import web search and HTTP tools conditionally to avoid import errors if deps missing
        try:
            from ai_os.tools.web_search_tool import WebSearchTool
            self.register(WebSearchTool())
        except ImportError:
            logger.warning("WebSearchTool not available - missing dependencies")
        try:
            from ai_os.tools.http_tool import HttpTool
            self.register(HttpTool())
        except ImportError:
            logger.warning("HttpTool not available - missing dependencies")

    def register(self, tool: Tool) -> None:
        """Register a tool."""
        self.tools[tool.name] = tool
        logger.info("Tool registered", tool=tool.name)

    def set_agent_permissions(self, agent_id: str, scopes: list[str]) -> None:
        """Set permission scopes for an agent."""
        self.agent_permissions[agent_id] = set(scopes)

    def _has_permission(self, agent_id: str, required_scope: str) -> bool:
        """Check if agent has permission for scope."""
        if required_scope == "default":
            return True
        scopes = self.agent_permissions.get(agent_id, set())
        return required_scope in scopes or "admin" in scopes

    @timed(TOOL_DURATION, labels={"tool_name": "execute"})
    async def execute(
        self,
        tool_name: str,
        agent_id: str,
        session_id: str,
        **kwargs
    ) -> ToolResult:
        """Execute a tool with safety checks.

        Args:
            tool_name: Name of tool to execute
            agent_id: ID of executing agent
            session_id: Session context
            **kwargs: Tool parameters

        Returns:
            ToolResult from execution

        Raises:
            ToolNotFoundError: If tool doesn't exist
            PermissionDeniedError: If agent lacks permission
            HarmfulActionError: If action is blocked by safety
            ApprovalRequiredError: If human approval required
        """
        # Get tool
        tool = self.tools.get(tool_name)
        if not tool:
            TOOL_EXECUTIONS.labels(
                tool_name=tool_name,
                status="error",
                verdict="not_found"
            ).inc()
            raise ToolNotFoundError(tool_name)

        # Check permissions
        if not self._has_permission(agent_id, tool.required_scope):
            TOOL_EXECUTIONS.labels(
                tool_name=tool_name,
                status="error",
                verdict="permission_denied"
            ).inc()
            raise PermissionDeniedError(
                agent_id,
                tool_name,
                tool.required_scope
            )

        # Validate input
        validation_errors = tool.validate_input(**kwargs)
        if validation_errors:
            raise ToolValidationError(tool_name, validation_errors)

        # Safety check
        if self.harm_classifier:
            proposal = ActionProposal(
                action_type=tool_name,
                action_details=kwargs,
                agent_id=agent_id,
                session_id=session_id
            )

            try:
                await self.harm_classifier.check(proposal)
            except HarmfulActionError:
                TOOL_EXECUTIONS.labels(
                    tool_name=tool_name,
                    status="blocked",
                    verdict="harmful"
                ).inc()
                raise
            except ApprovalRequiredError:
                TOOL_EXECUTIONS.labels(
                    tool_name=tool_name,
                    status="pending",
                    verdict="approval_required"
                ).inc()
                raise

        # Execute
        try:
            result = await tool.execute(**kwargs)

            TOOL_EXECUTIONS.labels(
                tool_name=tool_name,
                status="success" if result.success else "error",
                verdict="allowed"
            ).inc()

            return result

        except ToolTimeoutError:
            TOOL_EXECUTIONS.labels(
                tool_name=tool_name,
                status="timeout",
                verdict="timeout"
            ).inc()
            raise

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        """Get schemas for all registered tools."""
        return [tool.get_schema().__dict__ for tool in self.tools.values()]

    def list_tools(self) -> list[str]:
        """List all registered tool names."""
        return list(self.tools.keys())

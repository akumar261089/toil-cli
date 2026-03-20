"""Bash tool for executing shell commands in sandbox."""

import asyncio
import time
from typing import Any, Optional

import structlog

from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema
from ai_os.sandbox.manager import sandbox_manager


class BashTool(Tool):
    """Execute bash commands in sandbox."""

    def __init__(self):
        super().__init__(
            name="bash",
            description="Execute bash commands in sandbox",
            required_scope="shell"
        )
        self.timeout_seconds = 30.0
        self.logger = structlog.get_logger().bind(tool="bash")

    async def execute(self, **kwargs) -> ToolResult:
        """Execute bash command in sandbox.

        Args:
            command: Command to execute
            timeout: Optional timeout override
            session_id: Session ID for sandbox (required)

        Returns:
            ToolResult with stdout/stderr
        """
        command = kwargs.get('command')
        timeout = kwargs.get('timeout')
        session_id = kwargs.get('session_id')

        if not command:
            return ToolResult(
                success=False,
                error="'command' is required",
                duration_ms=0.0
            )

        if not session_id:
            return ToolResult(
                success=False,
                error="'session_id' is required for sandboxed bash tool",
                duration_ms=0.0
            )

        # Preprocessing: strip leading/trailing whitespace
        command = command.strip()
        # Validate no null bytes
        if '\x00' in command:
            return ToolResult(
                success=False,
                error="Command contains null bytes",
                duration_ms=0.0
            )

        effective_timeout = timeout or self.timeout_seconds
        start_time = time.time()

        try:
            # Execute command in sandbox
            result = await sandbox_manager.exec(
                session_id=session_id,
                command=command,
                timeout=int(effective_timeout)
            )

            duration_ms = (time.time() - start_time) * 1000

            # If timed out, set error message
            error_msg = result["stderr"]
            if result.get("timed_out", False):
                error_msg = f"Command timed out after {effective_timeout}s"

            return ToolResult(
                success=result["exit_code"] == 0 and not result.get("timed_out", False),
                output=result["stdout"],
                error=error_msg,
                exit_code=result["exit_code"],
                duration_ms=duration_ms
            )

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
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Session ID for sandbox"
                    }
                },
                "required": ["command", "session_id"]
            },
            required_scope=self.required_scope
        )

    def validate_input(self, **kwargs) -> list[str]:
        errors = []
        if "command" not in kwargs:
            errors.append("'command' is required")
        elif not isinstance(kwargs["command"], str):
            errors.append("'command' must be a string")
        if "session_id" not in kwargs:
            errors.append("'session_id' is required")
        elif not isinstance(kwargs["session_id"], str):
            errors.append("'session_id' must be a string")
        return errors

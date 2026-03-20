"""Code quality tool for linting in sandbox."""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional

import structlog

from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema
from ai_os.tools.bash_tool import BashTool


class CodeQualityTool(Tool):
    """Run code quality checks (linting) in sandbox."""

    def __init__(self):
        super().__init__(
            name="code_quality",
            description="Run code quality checks (linting) in sandbox",
            required_scope="code_quality"
        )
        self.bash_tool = BashTool()
        self.logger = structlog.get_logger().bind(tool="code_quality")

    async def execute(self, **kwargs) -> ToolResult:
        """Execute code quality operation.

        Args:
            op: Operation to perform (lint)
            session_id: Session ID for sandbox (required)
            path: Path to lint (default: ".")
            language: Programming language (default: "python")

        Returns:
            ToolResult with operation result
        """
        op = kwargs.get('op')
        session_id = kwargs.get('session_id')

        if not op:
            return ToolResult(
                success=False,
                error="'op' is required",
                duration_ms=0.0
            )

        if not session_id:
            return ToolResult(
                success=False,
                error="'session_id' is required for sandboxed code quality tool",
                duration_ms=0.0
            )

        start_time = time.time()

        try:
            if op == "lint":
                result = await self._lint(
                    kwargs.get('path', '.'),
                    kwargs.get('language', 'python'),
                    session_id
                )
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown code quality operation: {op}",
                    duration_ms=0.0
                )

            duration_ms = (time.time() - start_time) * 1000
            result["duration_ms"] = duration_ms
            return ToolResult(**result)

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )

    async def _lint(self, path: str, language: str, session_id: str) -> Dict[str, Any]:
        """Run linter for the specified language."""
        if language == "python":
            return await self._lint_python(path, session_id)
        elif language == "javascript":
            return await self._lint_javascript(path, session_id)
        else:
            return {
                "success": False,
                error=f"Unsupported language for linting: {language}"
            }

    async def _lint_python(self, path: str, session_id: str) -> Dict[str, Any]:
        """Run ruff on Python files."""
        # Run ruff with JSON output
        result = await self.bash_tool.execute(
            command=f"ruff check {path} --output-format=json",
            session_id=session_id
        )
        
        if not result.success and result.exit_code != 0:
            # ruff returns non-zero when issues are found, but we still want to parse the output
            pass

        # Parse ruff JSON output
        try:
            if result.output.strip():
                issues = json.loads(result.output)
            else:
                issues = []
        except json.JSONDecodeError:
            return {
                "success": False,
                error="Failed to parse ruff output"
            }

        # Convert to our format
        lint_issues = []
        total_errors = 0
        total_warnings = 0
        for issue in issues:
            # Map ruff severity to our severity
            # ruff doesn't have severity in the same way, but we can guess:
            #   E (error) and F (error) -> error
            #   W (warning) -> warning
            #   C (convention) -> warning? We'll treat as warning.
            # Actually, ruff's output includes a "category" field? Let's check the structure.
            # The standard ruff JSON output (as of v0.0.200) is a list of objects with:
            #   code, message, location (which has row, column, etc.)
            # We don't have severity. We'll assume that if the code starts with E or F, it's an error, else warning.
            code = issue.get("code", "")
            location = issue.get("location", {})
            if code.startswith(("E", "F")):
                severity = "error"
                total_errors += 1
            else:
                severity = "warning"
                total_warnings += 1

            lint_issues.append({
                "file": issue.get("filename", ""),
                "line": location.get("row", 0),
                "column": location.get("column", 0),
                "code": code,
                "message": issue.get("message", ""),
                "severity": severity
            })

        return {
            "success": True,
            "issues": lint_issues,
            "total_errors": total_errors,
            "total_warnings": total_warnings
        }

    async def _lint_javascript(self, path: str, session_id: str) -> Dict[str, Any]:
        """Run eslint on JavaScript files."""
        # Run eslint with JSON output
        result = await self.bash_tool.execute(
            command=f"eslint {path} -f json",
            session_id=session_id
        )
        
        if not result.success and result.exit_code != 0:
            # eslint returns non-zero when issues are found
            pass

        # Parse eslint JSON output
        try:
            if result.output.strip():
                # eslint returns an array of file results
                file_results = json.loads(result.output)
            else:
                file_results = []
        except json.JSONDecodeError:
            return {
                "success": False,
                error="Failed to parse eslint output"
            }

        # Convert to our format
        lint_issues = []
        total_errors = 0
        total_warnings = 0
        for file_result in file_results:
            file_path = file_result.get("filePath", "")
            messages = file_result.get("messages", [])
            for message in messages:
                # eslint message has: message, line, column, ruleId, severity (1 for warning, 2 for error)
                severity = "error" if message.get("severity") == 2 else "warning"
                if severity == "error":
                    total_errors += 1
                else:
                    total_warnings += 1

                lint_issues.append({
                    "file": file_path,
                    "line": message.get("line", 0),
                    "column": message.get("column", 0),
                    "code": message.get("ruleId", ""),
                    "message": message.get("message", ""),
                    "severity": severity
                })

        return {
            "success": True,
            "issues": lint_issues,
            "total_errors": total_errors,
            "total_warnings": total_warnings
        }

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "op": {
                        "type": "string",
                        "enum": ["lint"],
                        "description": "Code quality operation to perform"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Session ID for sandbox"
                    },
                    "path": {
                        "type": "string",
                        "description": "Path to lint (default: .)"
                    },
                   

"""Test runner tool for executing tests in sandbox."""

import asyncio
import time
import json
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

import structlog

from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema
from ai_os.tools.bash_tool import BashTool


class TestRunnerTool(Tool):
    """Run tests and measure coverage in sandbox."""

    def __init__(self):
        super().__init__(
            name="test_runner",
            description="Run tests and measure coverage in sandbox",
            required_scope="test"
        )
        self.bash_tool = BashTool()
        self.logger = structlog.get_logger().bind(tool="test_runner")

    async def execute(self, **kwargs) -> ToolResult:
        """Execute test operation.

        Args:
            op: Test operation (run, coverage)
            session_id: Session ID for sandbox (required)
            path: Path to test (default: ".")
            framework: Test framework (optional, auto-detected if not provided)
            coverage_threshold: Coverage threshold for alerts (default: 0.70)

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
                error="'session_id' is required for sandboxed test runner tool",
                duration_ms=0.0
            )

        start_time = time.time()

        try:
            if op == "run":
                result = await self._run(
                    kwargs.get('path', '.'),
                    kwargs.get('framework'),
                    session_id
                )
            elif op == "coverage":
                result = await self._coverage(
                    kwargs.get('path', '.'),
                    kwargs.get('coverage_threshold', 0.70),
                    session_id
                )
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown test operation: {op}",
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

    async def _run(self, path: str, framework: Optional[str], session_id: str) -> Dict[str, Any]:
        """Run tests and return results."""
        # Auto-detect framework if not provided
        if not framework:
            framework = await self._detect_framework(path, session_id)
            if not framework:
                return {
                    "success": False,
                    error="Could not detect test framework and none was specified"
                }

        # Run tests based on framework
        if framework == "pytest":
            return await self._run_pytest(path, session_id)
        elif framework == "jest":
            return await self._run_jest(path, session_id)
        elif framework == "go_test":
            return await self._run_go_test(path, session_id)
        else:
            return {
                "success": False,
                error=f"Unsupported test framework: {framework}"
            }

    async def _detect_framework(self, path: str, session_id: str) -> Optional[str]:
        """Auto-detect test framework by looking for configuration files."""
        # Check for pytest
        pytest_indicators = ["pytest.ini", "pyproject.toml", "setup.cfg"]
        for indicator in pytest_indicators:
            result = await self.bash_tool.execute(
                command=f"ls {path}/{indicator}",
                session_id=session_id
            )
            if result.success:
                # If we found a config file, check if it's for pytest
                if indicator == "pyproject.toml":
                    content_result = await self.bash_tool.execute(
                        command=f"cat {path}/{indicator}",
                        session_id=session_id
                    )
                    if content_result.success and "[tool.pytest" in content_result.output:
                        return "pytest"
                else:
                    return "pytest"

        # Check for jest
        package_json_result = await self.bash_tool.execute(
            command=f"ls {path}/package.json",
            session_id=session_id
        )
        if package_json_result.success:
            content_result = await self.bash_tool.execute(
                command=f"cat {path}/package.json",
                session_id=session_id
            )
            if content_result.success:
                try:
                    pkg = json.loads(content_result.output)
                    if "jest" in pkg.get("devDependencies", {}) or \
                       any("jest" in str(v) for v in pkg.get("scripts", {}).values()):
                        return "jest"
                except json.JSONDecodeError:
                    pass

        # Check for go test
        go_mod_result = await self.bash_tool.execute(
            command=f"ls {path}/go.mod",
            session_id=session_id
        )
        if go_mod_result.success:
            return "go_test"

        # Default: check for .py files
        py_files_result = await self.bash_tool.execute(
            command=f"find {path} -name '*.py' | head -1",
            session_id=session_id
        )
        if py_files_result.success and py_files_result.output.strip():
            return "pytest"

        # Default to jest if no .py files found
        return "jest"

    async def _run_pytest(self, path: str, session_id: str) -> Dict[str, Any]:
        """Run pytest tests."""
        # Run pytest with JUnit XML output
        result = await self.bash_tool.execute(
            command=f"pytest --tb=short --junit-xml=/tmp/results.xml {path}",
            session_id=session_id
        )
        
        if not result.success:
            # Even if tests fail, we still want to parse the XML if it exists
            pass

        # Parse JUnit XML
        try:
            xml_result = await self.bash_tool.execute(
                command="cat /tmp/results.xml",
                session_id=session_id
            )
            if xml_result.success:
                test_result = self._parse_junit_xml(xml_result.output)
                return {
                    "success": True,
                    **test_result
                }
            else:
                # If we can't parse XML, return basic result based on exit code
                passed = 0 if result.exit_code != 0 else 1  # Simplistic
                failed = 1 if result.exit_code != 0 else 0
                return {
                    "success": True,
                    "passed": passed,
                    "failed": failed,
                    "errors": [],
                    "skipped": 0,
                    "framework": "pytest"
                }
        except Exception as e:
            return {
                "success": False,
                error=f"Failed to parse test results: {str(e)}"
            }

    async def _run_jest(self, path: str, session_id: str) -> Dict[str, Any]:
        """Run Jest tests."""
        # Run jest with JSON output
        result = await self.bash_tool.execute(
            command=f"jest --json --outputFile=/tmp/results.json {path}",
            session_id=session_id
        )
        
        if not result.success:
            # Even if tests fail, we still want to parse the JSON if it exists
            pass

        # Parse Jest JSON
        try:
            json_result = await self.bash_tool.execute(
  

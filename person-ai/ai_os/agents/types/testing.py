"""TestingAgent implementation for test generation, execution, and reporting.

This agent specializes in:
- Test case generation
- Test execution
- Coverage analysis
- Failure diagnosis
- Test report generation
"""

from __future__ import annotations

import json
from typing import Any, Optional
from datetime import datetime
from enum import Enum, auto

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentState
from ai_os.skills.registry import SkillInvoker

logger = structlog.get_logger()


class TestFramework(Enum):
    """Supported test frameworks."""
    PYTEST = "pytest"
    JEST = "jest"
    JUNIT = "junit"
    GO_TEST = "go_test"


class TestType(Enum):
    """Types of tests."""
    UNIT = auto()
    INTEGRATION = auto()
    E2E = auto()
    PERFORMANCE = auto()
    SECURITY = auto()


class TestingAgent(Agent):
    """Agent for testing tasks and quality assurance.

    Capabilities:
    - Test case generation
    - Test execution
    - Coverage analysis
    - Failure diagnosis
    - Test report generation

    State Machine:
    IDLE → RECEIVE_TARGET → ANALYZE_CODE → GENERATE_TESTS → EXECUTE → ANALYZE_RESULTS → REPORT → IDLE
    """

    def __init__(
        self,
        config: AgentConfig,
        context: Optional[AgentContext] = None,
    ):
        """Initialize TestingAgent.

        Args:
            config: Agent configuration
            context: Optional runtime context
        """
        super().__init__(config, context)
        self._skill_invoker = SkillInvoker()
        self._testing_state: dict[str, Any] = {
            "target": None,
            "code_analysis": None,
            "test_cases": [],
            "test_code": None,
            "execution_results": None,
            "coverage_report": None,
            "final_report": None,
        }
        self._log = logger.bind(
            component="testing_agent",
            agent_id=self.agent_id,
            agent_type="testing"
        )

    async def initialize(self) -> None:
        """Initialize the testing agent."""
        self._log.info("testing_agent_initializing")
        await self._skill_invoker.initialize()
        self._log.info("testing_agent_initialized")

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Execute a testing task.

        Args:
            task: Task specification containing:
                - target: Code or file path to test
                - test_type: Type of tests to generate (unit, integration, e2e)
                - framework: Test framework to use
                - language: Programming language
                - coverage_target: Target coverage percentage
                - context: Additional context

        Returns:
            Testing result with test cases, execution results, and report
        """
        target = task.get("target", "")
        test_type_str = task.get("test_type", "unit")
        framework_str = task.get("framework", "pytest")
        language = task.get("language", "python")
        coverage_target = task.get("coverage_target", 80)
        context = task.get("context", {})

        self._log.info(
            "testing_task_started",
            test_type=test_type_str,
            framework=framework_str
        )

        try:
            # Parse test type and framework
            test_type = self._parse_test_type(test_type_str)
            framework = self._parse_framework(framework_str)

            self._testing_state["target"] = target

            # Step 1: Analyze target code
            code_analysis = await self._analyze_code(target, language)
            self._testing_state["code_analysis"] = code_analysis

            # Step 2: Generate test cases
            test_cases = await self._generate_test_cases(
                target, code_analysis, test_type, framework, language, context
            )
            self._testing_state["test_cases"] = test_cases

            # Step 3: Generate test code
            test_code = await self._generate_test_code(
                test_cases, framework, language, context
            )
            self._testing_state["test_code"] = test_code

            # Step 4: Execute tests (if requested)
            execution_results = None
            if task.get("execute", True):
                execution_results = await self._execute_tests(
                    test_code, framework, language
                )
                self._testing_state["execution_results"] = execution_results

            # Step 5: Analyze coverage
            coverage_report = await self._analyze_coverage(
                execution_results, code_analysis, coverage_target
            )
            self._testing_state["coverage_report"] = coverage_report

            # Step 6: Generate final report
            final_report = await self._generate_report(
                test_cases, execution_results, coverage_report
            )
            self._testing_state["final_report"] = final_report

            self._log.info(
                "testing_task_completed",
                test_cases_count=len(test_cases),
                passed=execution_results.get("passed", 0) if execution_results else 0
            )

            return {
                "status": "success",
                "test_type": test_type.name.lower(),
                "framework": framework.value,
                "test_cases": test_cases,
                "test_code": test_code,
                "execution_results": execution_results,
                "coverage_report": coverage_report,
                "report": final_report,
                "metadata": {
                    "test_cases_count": len(test_cases),
                    "coverage_achieved": coverage_report.get("percentage", 0),
                    "coverage_target_met": coverage_report.get("target_met", False),
                    "completed_at": datetime.utcnow().isoformat(),
                }
            }

        except Exception as e:
            self._log.error("testing_task_failed", error=str(e))
            return {
                "status": "error",
                "target": target,
                "error": str(e),
                "partial_results": self._testing_state
            }

    def _parse_test_type(self, test_type_str: str) -> TestType:
        """Parse test type string to enum."""
        mapping = {
            "unit": TestType.UNIT,
            "integration": TestType.INTEGRATION,
            "e2e": TestType.E2E,
            "performance": TestType.PERFORMANCE,
            "security": TestType.SECURITY,
        }
        return mapping.get(test_type_str.lower(), TestType.UNIT)

    def _parse_framework(self, framework_str: str) -> TestFramework:
        """Parse framework string to enum."""
        mapping = {
            "pytest": TestFramework.PYTEST,
            "jest": TestFramework.JEST,
            "junit": TestFramework.JUNIT,
            "go_test": TestFramework.GO_TEST,
        }
        return mapping.get(framework_str.lower(), TestFramework.PYTEST)

    async def _analyze_code(
        self,
        target: str,
        language: str
    ) -> dict[str, Any]:
        """Analyze target code.

        Args:
            target: Code or file path
            language: Programming language

        Returns:
            Code analysis result
        """
        self._log.debug("analyzing_code", language=language)

        # Get code content
        code = target
        if target.endswith(f".{self._get_extension(language)}"):
            # It's a file path, read it
            try:
                result = await self._skill_invoker.invoke(
                    skill_id="file_read",
                    parameters={"path": target},
                    agent_id=self.agent_id
                )
                code = result.get("content", target)
            except Exception:
                pass  # Use target as code

        # Analyze code structure
        analysis_result = await self._skill_invoker.invoke(
            skill_id="code_analysis",
            parameters={
                "code": code,
                "language": language,
                "analysis_type": "testability"
            },
            agent_id=self.agent_id
        )

        return {
            "functions": analysis_result.get("functions", []),
            "classes": analysis_result.get("classes", []),
            "complexity": analysis_result.get("complexity", {}),
            "testable_units": analysis_result.get("testable_units", []),
            "edge_cases": analysis_result.get("edge_cases", []),
        }

    async def _generate_test_cases(
        self,
        target: str,
        code_analysis: dict[str, Any],
        test_type: TestType,
        framework: TestFramework,
        language: str,
        context: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Generate test cases.

        Args:
            target: Target code
            code_analysis: Code analysis result
            test_type: Type of tests
            framework: Test framework
            language: Programming language
            context: Additional context

        Returns:
            List of test cases
        """
        self._log.debug("generating_test_cases", test_type=test_type.name)

        # Use test_generate skill
        result = await self._skill_invoker.invoke(
            skill_id="test_generate",
            parameters={
                "code": target,
                "language": language,
                "framework": framework.value,
                "test_type": test_type.name.lower(),
                "testable_units": code_analysis.get("testable_units", []),
                "edge_cases": code_analysis.get("edge_cases", []),
            },
            agent_id=self.agent_id
        )

        test_cases = result.get("test_cases", [])

        # Enhance test cases with metadata
        for i, tc in enumerate(test_cases):
            tc["id"] = f"test_{i + 1}"
            tc["priority"] = self._calculate_priority(tc)
            tc["estimated_execution_time_ms"] = 100  # Default estimate

        return test_cases

    async def _generate_test_code(
        self,
        test_cases: list[dict[str, Any]],
        framework: TestFramework,
        language: str,
        context: dict[str, Any]
    ) -> str:
        """Generate test code from test cases.

        Args:
            test_cases: List of test cases
            framework: Test framework
            language: Programming language
            context: Additional context

        Returns:
            Generated test code
        """
        self._log.debug("generating_test_code", framework=framework.value)

        # Generate framework-specific test code
        if framework == TestFramework.PYTEST:
            return self._generate_pytest_code(test_cases, context)
        elif framework == TestFramework.JEST:
            return self._generate_jest_code(test_cases, context)
        elif framework == TestFramework.JUNIT:
            return self._generate_junit_code(test_cases, context)
        elif framework == TestFramework.GO_TEST:
            return self._generate_go_test_code(test_cases, context)
        else:
            return self._generate_pytest_code(test_cases, context)

    def _generate_pytest_code(
        self,
        test_cases: list[dict[str, Any]],
        context: dict[str, Any]
    ) -> str:
        """Generate pytest code."""
        lines = [
            "import pytest",
            "from unittest.mock import Mock, patch",
            "",
            f"# Generated test suite for {context.get('target_name', 'target')}",
            "",
        ]

        # Group by function/class
        grouped = {}
        for tc in test_cases:
            target = tc.get("target", "unknown")
            if target not in grouped:
                grouped[target] = []
            grouped[target].append(tc)

        for target, cases in grouped.items():
            lines.extend([
                f"class Test{target.replace('_', ' ').title().replace(' ', '')}:",
                f'    """Tests for {target}."""',
                "",
            ])

            for tc in cases:
                lines.extend([
                    f"    def test_{tc.get('name', 'case').replace(' ', '_').lower()}(self):",
                    f"        \"\"\"{tc.get('description', 'Test case')}\"\"\"",
                    f"        # Arrange",
                    f"        {tc.get('arrange', 'pass')}",
                    f"",
                    f"        # Act",
                    f"        {tc.get('act', 'result = None')}",
                    f"",
                    f"        # Assert",
                    f"        {tc.get('assert', 'assert result is not None')}",
                    "",
                ])

        return "\n".join(lines)

    def _generate_jest_code(
        self,
        test_cases: list[dict[str, Any]],
        context: dict[str, Any]
    ) -> str:
        """Generate Jest code."""
        lines = [
            f"// Generated test suite for {context.get('target_name', 'target')}",
            "",
            "describe('Test Suite', () => {",
        ]

        for tc in test_cases:
            lines.extend([
                f"  test('{tc.get('name', 'test case')}', () => {{",
                f"    // Arrange",
                f"    {tc.get('arrange', '')}",
                f"",
                f"    // Act",
                f"    {tc.get('act', 'const result = null;')}",
                f"",
                f"    // Assert",
                f"    {tc.get('assert', 'expect(result).toBeDefined();')}",
                f"  }});",
                "",
            ])

        lines.append("});")
        return "\n".join(lines)

    def _generate_junit_code(
        self,
        test_cases: list[dict[str, Any]],
        context: dict[str, Any]
    ) -> str:
        """Generate JUnit code."""
        lines = [
            "import org.junit.jupiter.api.Test;",
            "import static org.junit.jupiter.api.Assertions.*;",
            "",
            f"// Generated test suite for {context.get('target_name', 'target')}",
            "",
            "public class GeneratedTests {",
        ]

        for tc in test_cases:
            test_name = tc.get('name', 'testCase').replace(' ', '_')
            lines.extend([
                f"",
                f"    @Test",
                f"    public void test{test_name.capitalize()}() {{",
                f"        // Arrange",
                f"        {tc.get('arrange', '')}",
                f"",
                f"        // Act",
                f"        {tc.get('act', 'var result = null;')}",
                f"",
                f"        // Assert",
                f"        {tc.get('assert', 'assertNotNull(result);')}",
                "    }",
            ])

        lines.extend(["", "}"])
        return "\n".join(lines)

    def _generate_go_test_code(
        self,
        test_cases: list[dict[str, Any]],
        context: dict[str, Any]
    ) -> str:
        """Generate Go test code."""
        lines = [
            "package main",
            "",
            "import (",
            '    "testing"',
            ")",
            "",
            f"// Generated test suite for {context.get('target_name', 'target')}",
        ]

        for tc in test_cases:
            test_name = tc.get('name', 'TestCase').replace(' ', '')
            lines.extend([
                "",
                f"func Test{test_name}(t *testing.T) {{",
                f"    // Arrange",
                f"    {tc.get('arrange', '')}",
                f"",
                f"    // Act",
                f"    {tc.get('act', 'result := nil')}",
                f"",
                f"    // Assert",
                f"    {tc.get('assert', 'if result == nil { t.Error(\"result is nil\") }')}",
                f"}}",
            ])

        return "\n".join(lines)

    async def _execute_tests(
        self,
        test_code: str,
        framework: TestFramework,
        language: str
    ) -> dict[str, Any]:
        """Execute tests.

        Args:
            test_code: Test code to execute
            framework: Test framework
            language: Programming language

        Returns:
            Execution results
        """
        self._log.debug("executing_tests", framework=framework.value)

        # Use test_execute skill
        result = await self._skill_invoker.invoke(
            skill_id="test_execute",
            parameters={
                "test_code": test_code,
                "framework": framework.value,
                "language": language,
            },
            agent_id=self.agent_id
        )

        return {
            "passed": result.get("passed", 0),
            "failed": result.get("failed", 0),
            "skipped": result.get("skipped", 0),
            "total": result.get("total", 0),
            "duration_ms": result.get("duration_ms", 0),
            "failures": result.get("failures", []),
            "success": result.get("success", False),
        }

    async def _analyze_coverage(
        self,
        execution_results: Optional[dict[str, Any]],
        code_analysis: dict[str, Any],
        coverage_target: float
    ) -> dict[str, Any]:
        """Analyze test coverage.

        Args:
            execution_results: Test execution results
            code_analysis: Code analysis result
            coverage_target: Target coverage percentage

        Returns:
            Coverage report
        """
        self._log.debug("analyzing_coverage", target=coverage_target)

        # Calculate coverage based on testable units
        testable_units = code_analysis.get("testable_units", [])
        total_units = len(testable_units)

        # Estimate coverage based on execution results
        if execution_results:
            passed = execution_results.get("passed", 0)
            total = execution_results.get("total", 1)
            coverage = min((passed / total) * 100, 100) if total > 0 else 0
        else:
            # Estimate based on test cases
            coverage = min(len(self._testing_state.get("test_cases", [])) * 10, 100)

        return {
            "percentage": round(coverage, 2),
            "target": coverage_target,
            "target_met": coverage >= coverage_target,
            "total_units": total_units,
            "covered_units": int(total_units * coverage / 100),
            "uncovered_units": [
                u for u in testable_units
                if u not in [tc.get("target") for tc in self._testing_state.get("test_cases", [])]
            ],
        }

    async def _generate_report(
        self,
        test_cases: list[dict[str, Any]],
        execution_results: Optional[dict[str, Any]],
        coverage_report: dict[str, Any]
    ) -> dict[str, Any]:
        """Generate final test report.

        Args:
            test_cases: List of test cases
            execution_results: Test execution results
            coverage_report: Coverage report

        Returns:
            Final report
        """
        self._log.debug("generating_report")

        report = {
            "title": "Test Execution Report",
            "summary": {
                "total_test_cases": len(test_cases),
                "passed": execution_results.get("passed", 0) if execution_results else 0,
                "failed": execution_results.get("failed", 0) if execution_results else 0,
                "skipped": execution_results.get("skipped", 0) if execution_results else 0,
                "coverage_percentage": coverage_report.get("percentage", 0),
                "coverage_target_met": coverage_report.get("target_met", False),
            },
            "test_cases": [
                {
                    "id": tc.get("id"),
                    "name": tc.get("name"),
                    "description": tc.get("description"),
                    "priority": tc.get("priority"),
                }
                for tc in test_cases
            ],
            "recommendations": self._generate_recommendations(
                test_cases, execution_results, coverage_report
            ),
            "generated_at": datetime.utcnow().isoformat(),
        }

        return report

    def _generate_recommendations(
        self,
        test_cases: list[dict[str, Any]],
        execution_results: Optional[dict[str, Any]],
        coverage_report: dict[str, Any]
    ) -> list[str]:
        """Generate recommendations based on results."""
        recommendations = []

        if not coverage_report.get("target_met", False):
            recommendations.append(
                f"Increase test coverage to meet target of {coverage_report.get('target', 80)}%"
            )

        if execution_results and execution_results.get("failed", 0) > 0:
            recommendations.append(
                f"Address {execution_results['failed']} failing test(s)"
            )

        if len(test_cases) < 5:
            recommendations.append("Consider adding more test cases for better coverage")

        # Check for edge case coverage
        has_edge_cases = any("edge" in tc.get("name", "").lower() for tc in test_cases)
        if not has_edge_cases:
            recommendations.append("Add edge case tests for robustness")

        return recommendations

    def _calculate_priority(self, test_case: dict[str, Any]) -> str:
        """Calculate priority for a test case."""
        name = test_case.get("name", "").lower()

        if any(kw in name for kw in ["critical", "security", "auth"]):
            return "high"
        elif any(kw in name for kw in ["edge", "error", "exception"]):
            return "medium"
        return "low"

    def _get_extension(self, language: str) -> str:
        """Get file extension for language."""
        extensions = {
            "python": "py",
            "javascript": "js",
            "typescript": "ts",
            "java": "java",
            "go": "go",
        }
        return extensions.get(language.lower(), "txt")

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._log.info("testing_agent_cleaning_up")
        await self._skill_invoker.cleanup()
        self._testing_state.clear()
        self._log.info("testing_agent_cleaned_up")

    def to_dict(self) -> dict[str, Any]:
        """Convert agent to dictionary representation."""
        base_dict = super().to_dict()
        base_dict["testing_state"] = self._testing_state
        return base_dict

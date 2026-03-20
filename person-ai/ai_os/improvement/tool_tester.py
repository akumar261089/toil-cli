"""Tool tester for Phase 6 self-improvement.

Implements ToolTester for auto-generating tests and running them in sandbox.
"""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import structlog

from ai_os.core.model_router import ModelRouter
from ai_os.improvement.gap_detector import ToolGap
from ai_os.improvement.tool_generator import GeneratedTool
from ai_os.sandbox.manager import SandboxManager
from ai_os.tools.executor import ToolExecutor
from ai_os.tools.base import Tool, ToolResult

logger = structlog.get_logger()


@dataclass
class TestResult:
    """Result of tool testing."""
    tool_id: str = ""
    tool_name: str = ""
    passed: bool = False
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    test_details: List[Dict[str, Any]] = field(default_factory=list)
    error_messages: List[str] = field(default_factory=list)
    execution_time_ms: int = 0
    tested_at: datetime = field(default_factory=datetime.utcnow)


class ToolTester:
    """Tests generated tools by auto-generating test cases and running them."""
    
    def __init__(
        self,
        model_router: ModelRouter,
        sandbox_manager: SandboxManager,
        tool_executor: ToolExecutor,
        tests_directory: str = "ai_os/tools/generated/tests"
    ):
        """Initialize tool tester.
        
        Args:
            model_router: Router for LLM calls
            sandbox_manager: Manager for sandbox execution
            tool_executor: Executor for running tools
            tests_directory: Directory to save generated test files
        """
        self.model_router = model_router
        self.sandbox_manager = sandbox_manager
        self.tool_executor = tool_executor
        self.tests_directory = Path(tests_directory)
        self.tests_directory.mkdir(parents=True, exist_ok=True)
        self.logger = logger.bind(component="tool_tester")
    
    async def test(self, generated_tool: GeneratedTool, gap: ToolGap) -> TestResult:
        """Test a generated tool by generating and running test cases.
        
        Args:
            generated_tool: Tool to test
            gap: ToolGap that the tool addresses
            
        Returns:
            TestResult with testing outcome
        """
        self.logger.info(
            "Starting tool testing",
            tool_id=generated_tool.id,
            tool_name=generated_tool.name,
            gap_id=gap.id
        )
        
        start_time = datetime.utcnow()
        
        try:
            # Generate test cases from gap
            test_cases = await self._generate_test_cases(gap)
            
            if not test_cases:
                self.logger.warning(
                    "No test cases generated for tool",
                    tool_id=generated_tool.id
                )
                return TestResult(
                    tool_id=generated_tool.id,
                    tool_name=generated_tool.name,
                    passed=False,
                    total_tests=0,
                    passed_tests=0,
                    failed_tests=0,
                    error_messages=["No test cases could be generated"],
                    execution_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000)
                )
            
            # Run tests in sandbox
            test_result = await self._run_tests_in_sandbox(
                generated_tool, 
                test_cases
            )
            
            # Update tool status based on test results
            if test_result.passed_tests == test_result.total_tests and test_result.total_tests > 0:
                generated_tool.status = "test_passed"
            else:
                generated_tool.status = "test_failed"
            
            generated_tool.test_results = {
                "total_tests": test_result.total_tests,
                "passed_tests": test_result.passed_tests,
                "failed_tests": test_result.failed_tests,
                "test_details": test_result.test_details
            }
            
            self.logger.info(
                "Tool testing completed",
                tool_id=generated_tool.id,
                tool_name=generated_tool.name,
                passed=test_result.passed,
                passed_tests=test_result.passed_tests,
                total_tests=test_result.total_tests
            )
            
            return test_result
            
        except Exception as e:
            self.logger.error(
                "Failed to test tool",
                error=str(e),
                tool_id=generated_tool.id,
                exc_info=True
            )
            
            return TestResult(
                tool_id=generated_tool.id,
                tool_name=generated_tool.name,
                passed=False,
                total_tests=0,
                passed_tests=0,
                failed_tests=0,
                error_messages=[f"Testing failed with error: {str(e)}"],
                execution_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000)
            )
    
    async def _generate_test_cases(self, gap: ToolGap) -> List[Dict[str, Any]]:
        """Generate test cases for a tool based on the gap description.
        
        Args:
            gap: ToolGap to generate test cases for
            
        Returns:
            List of test case dictionaries
        """
        self.logger.info(
            "Generating test cases from gap",
            gap_id=gap.id
        )
        
        # Create prompt for test case generation
        prompt = self._create_test_generation_prompt(gap)
        
        try:
            # Generate test cases using model router
            response = await self.model_router.generate(
                TaskType.REASONING,
                prompt,
                max_tokens=1500,
                temperature=0.3
            )
            
            # Extract JSON from response
            if hasattr(response, 'text'):
                response_text = response.text
            elif isinstance(response, dict) and 'text' in response:
                response_text = response['text']
            else:
                response_text = str(response)
            
            # Try to parse as JSON
            test_cases = json.loads(response_text)
            
            # Ensure it's a list
            if not isinstance(test_cases, list):
                test_cases = [test_cases] if isinstance(test_cases, dict) else []
            
            self.logger.info(
                "Generated test cases",
                gap_id=gap.id,
                count=len(test_cases)
            )
            
            return test_cases
            
        except json.JSONDecodeError as e:
            self.logger.error(
                "Failed to parse test cases as JSON",
                error=str(e),
                gap_id=gap.id,
                response_text=response_text[:200] if 'response_text' in locals() else "N/A"
            )
            # Fallback to basic test cases
            return self._generate_fallback_test_cases(gap)
        except Exception as e:
            self.logger.error(
                "Failed to generate test cases",
                error=str(e),
                gap_id=gap.id
            )
            return self._generate_fallback_test_cases(gap)
    
    def _create_test_generation_prompt(self, gap: ToolGap) -> str:
        """Create prompt for LLM to generate test cases.
        
        Args:
            gap: ToolGap to generate test cases for
            
        Returns:
            Prompt string
        """
        return f"""
You are an expert software engineer tasked with generating test cases for a new tool.

TOOL GAP DESCRIPTION:
{gap.description}

REQUIREMENTS:
1. Generate a JSON array of test cases for testing a tool that addresses this gap
2. Each test case should be an object with:
   - "name": Descriptive

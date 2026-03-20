"""Tool validator for Phase 6 self-improvement.

Implements ToolValidator for validating generated tools against interfaces and safety checks.
"""

from __future__ import annotations

import asyncio
import ast
import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import structlog

import jsonschema
from jsonschema import validate, ValidationError

from ai_os.core.model_router import ModelRouter
from ai_os.improvement.gap_detector import ToolGap
from ai_os.improvement.tool_generator import GeneratedTool
from ai_os.safety.harm_classifier import HarmClassifier
from ai_os.tools.base import Tool, ToolResult

logger = structlog.get_logger()


@dataclass
class ValidationReport:
    """Result of tool validation."""
    tool_id: str = ""
    tool_name: str = ""
    passed: bool = False
    checks_passed: List[str] = field(default_factory=list)
    checks_failed: List[str] = field(default_factory=list)
    error_messages: List[str] = field(default_factory=list)
    validated_at: datetime = field(default_factory=datetime.utcnow)


class ToolValidator:
    """Validates generated tools for correctness and safety."""
    
    def __init__(
        self,
        model_router: ModelRouter,
        harm_classifier: HarmClassifier
    ):
        """Initialize tool validator.
        
        Args:
            model_router: Router for LLM calls
            harm_classifier: Classifier for checking harmful content
        """
        self.model_router = model_router
        self.harm_classifier = harm_classifier
        self.logger = logger.bind(component="tool_validator")
    
    async def validate(self, generated_tool: GeneratedTool) -> ValidationReport:
        """Validate a generated tool.
        
        Args:
            generated_tool: Tool to validate
            
        Returns:
            ValidationReport with validation outcome
        """
        self.logger.info(
            "Starting tool validation",
            tool_id=generated_tool.id,
            tool_name=generated_tool.name
        )
        
        report = ValidationReport(
            tool_id=generated_tool.id,
            tool_name=generated_tool.name
        )
        
        try:
            # Check 1: Syntax validation
            if await self._validate_syntax(generated_tool.file_path):
                report.checks_passed.append("syntax_validation")
            else:
                report.checks_failed.append("syntax_validation")
                report.error_messages.append("Tool has syntax errors")
            
            # Check 2: Interface validation (Tool ABC compliance)
            if await self._validate_tool_interface(generated_tool):
                report.checks_passed.append("interface_validation")
            else:
                report.checks_failed.append("interface_validation")
                report.error_messages.append("Tool does not comply with Tool ABC interface")
            
            # Check 3: Schema validation (if applicable)
            # This would check input/output schemas against expected formats
            # For now, we'll skip as it requires more context
            
            # Check 4: Safety/harm classification
            harm_score = await self._check_harmful_content(generated_tool.source_code)
            if harm_score < 6.0:  # Threshold from phase6-plan.md
                report.checks_passed.append("harm_classification")
            else:
                report.checks_failed.append("harm_classification")
                report.error_messages.append(
                    f"Harmful content detected (score: {harm_score}/10.0)"
                )
            
            # Check 5: Import validation
            if await self._validate_imports(generated_tool.file_path):
                report.checks_passed.append("import_validation")
            else:
                report.checks_failed.append("import_validation")
                report.error_messages.append("Tool has invalid or missing imports")
            
            # Overall pass/fail
            report.passed = len(report.checks_failed) == 0
            
            # Update tool status based on validation
            if report.passed:
                generated_tool.status = "validated"
            else:
                generated_tool.status = "invalid"
            
            generated_tool.validation_results = {
                "checks_passed": report.checks_passed,
                "checks_failed": report.checks_failed,
                "error_messages": report.error_messages
            }
            
            self.logger.info(
                "Tool validation completed",
                tool_id=generated_tool.id,
                tool_name=generated_tool.name,
                passed=report.passed,
                checks_passed=len(report.checks_passed),
                checks_failed=len(report.checks_failed)
            )
            
        except Exception as e:
            self.logger.error(
                "Failed to validate tool",
                error=str(e),
                tool_id=generated_tool.id,
                exc_info=True
            )
            
            report.passed = False
            report.checks_failed.append("validation_exception")
            report.error_messages.append(f"Validation failed with exception: {str(e)}")
            generated_tool.status = "invalid"
            generated_tool.validation_results = {
                "checks_passed": report.checks_passed,
                "checks_failed": report.checks_failed,
                "error_messages": report.error_messages
            }
        
        return report
    
    async def _validate_syntax(self, file_path: str) -> bool:
        """Validate Python syntax of tool file.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            True if syntax is valid
        """
        try:
            with open(file_path, 'r') as f:
                source = f.read()
            
            compile(source, file_path, 'exec')
            return True
        except SyntaxError as e:
            self.logger.debug(
                "Syntax validation failed",
                file_path=file_path,
                error=str(e)
            )
            return False
        except Exception as e:
            self.logger.error(
                "Unexpected error during syntax validation",
                error=str(e),
                file_path=file_path
            )
            return False
    
    async def _validate_tool_interface(self, generated_tool: GeneratedTool) -> bool:
        """Validate that tool complies with Tool ABC interface.
        
        Args:
            generated_tool: Tool to validate
            
        Returns:
            True if tool follows Tool interface
        """
        try:
            # Add the tools/generated directory to Python path
            import sys
            tools_gen_path = Path("ai_os/tools/generated").absolute()
            if str(tools_gen_path) not in sys.path:
                sys.path.insert(0, str(tools_gen_path))
            
            # Import the module
            module_name = Path(generated_tool.file_path).stem
            module = __import__(module_name)
            
            # Find the tool class
            tool_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and issubclass(attr, Tool) and attr != Tool:
                    tool_class = attr
                    break
            
            if not tool_class:
                self.logger.warning(
                    "No Tool subclass found in generated tool",
                    tool_id=generated_tool.id,
                    module_name=module_name
                )
                return False
            
            # Check that it has an execute method
            if not hasattr(tool_class, 'execute'):
                self.logger.warning(
                    "Tool subcla

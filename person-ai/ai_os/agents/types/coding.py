"""CodingAgent implementation for code generation, analysis, and refactoring.

This agent specializes in:
- Code generation from specifications
- Code review and analysis
- Refactoring and optimization
- Documentation generation
- Test-aware development
"""

from __future__ import annotations

import re
from typing import Any, Optional
from datetime import datetime
from enum import Enum, auto

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentState
from ai_os.skills.registry import SkillInvoker

logger = structlog.get_logger()


class CodingTaskType(Enum):
    """Types of coding tasks."""
    GENERATE = auto()
    ANALYZE = auto()
    REFACTOR = auto()
    DOCUMENT = auto()
    REVIEW = auto()


class CodingAgent(Agent):
    """Agent for coding tasks and software development.

    Capabilities:
    - Code generation from specifications
    - Code review and analysis
    - Refactoring and optimization
    - Documentation generation
    - Test-aware development

    State Machine:
    IDLE → RECEIVE_SPEC → ANALYZE_CODEBASE → GENERATE → REVIEW → TEST → COMMIT → IDLE
    """

    def __init__(
        self,
        config: AgentConfig,
        context: Optional[AgentContext] = None,
    ):
        """Initialize CodingAgent.

        Args:
            config: Agent configuration
            context: Optional runtime context
        """
        super().__init__(config, context)
        self._skill_invoker = SkillInvoker()
        self._coding_state: dict[str, Any] = {
            "task_type": None,
            "specification": None,
            "codebase_analysis": None,
            "generated_code": None,
            "review_results": None,
            "test_results": None,
            "final_output": None,
        }
        self._log = logger.bind(
            component="coding_agent",
            agent_id=self.agent_id,
            agent_type="coding"
        )

    async def initialize(self) -> None:
        """Initialize the coding agent."""
        self._log.info("coding_agent_initializing")
        await self._skill_invoker.initialize()
        self._log.info("coding_agent_initialized")

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Execute a coding task.

        Args:
            task: Task specification containing:
                - task_type: Type of coding task
                - specification: Code specification or requirements
                - language: Target programming language
                - context: Additional context (file paths, existing code)
                - include_tests: Whether to generate tests

        Returns:
            Coding task result
        """
        task_type_str = task.get("task_type", "generate")
        specification = task.get("specification", "")
        language = task.get("language", "python")
        context = task.get("context", {})
        include_tests = task.get("include_tests", True)

        self._log.info(
            "coding_task_started",
            task_type=task_type_str,
            language=language
        )

        try:
            # Parse task type
            task_type = self._parse_task_type(task_type_str)
            self._coding_state["task_type"] = task_type.name
            self._coding_state["specification"] = specification

            # Step 1: Analyze codebase if context provided
            if context.get("existing_files"):
                analysis = await self._analyze_codebase(
                    context["existing_files"],
                    language
                )
                self._coding_state["codebase_analysis"] = analysis

            # Step 2: Execute based on task type
            if task_type == CodingTaskType.GENERATE:
                result = await self._generate_code(specification, language, context)
            elif task_type == CodingTaskType.ANALYZE:
                result = await self._analyze_code(specification, language)
            elif task_type == CodingTaskType.REFACTOR:
                result = await self._refactor_code(specification, context)
            elif task_type == CodingTaskType.DOCUMENT:
                result = await self._generate_documentation(specification, context)
            elif task_type == CodingTaskType.REVIEW:
                result = await self._review_code(specification, context)
            else:
                raise ValueError(f"Unknown task type: {task_type}")

            self._coding_state["generated_code"] = result

            # Step 3: Review generated code
            if task_type in {CodingTaskType.GENERATE, CodingTaskType.REFACTOR}:
                review = await self._review_code_result(result, language)
                self._coding_state["review_results"] = review

            # Step 4: Generate tests if requested
            if include_tests and task_type == CodingTaskType.GENERATE:
                tests = await self._generate_tests(result, language)
                self._coding_state["test_results"] = tests
                result["tests"] = tests

            # Step 5: Finalize output
            final_output = await self._finalize_output(result, task_type)
            self._coding_state["final_output"] = final_output

            self._log.info("coding_task_completed", task_type=task_type_str)

            return {
                "status": "success",
                "task_type": task_type_str,
                "language": language,
                "result": final_output,
                "metadata": {
                    "lines_of_code": self._count_lines(result),
                    "completed_at": datetime.utcnow().isoformat(),
                }
            }

        except Exception as e:
            self._log.error("coding_task_failed", error=str(e))
            return {
                "status": "error",
                "task_type": task_type_str,
                "error": str(e),
                "partial_results": self._coding_state
            }

    def _parse_task_type(self, task_type_str: str) -> CodingTaskType:
        """Parse task type string to enum."""
        mapping = {
            "generate": CodingTaskType.GENERATE,
            "analyze": CodingTaskType.ANALYZE,
            "refactor": CodingTaskType.REFACTOR,
            "document": CodingTaskType.DOCUMENT,
            "review": CodingTaskType.REVIEW,
        }
        return mapping.get(task_type_str.lower(), CodingTaskType.GENERATE)

    async def _analyze_codebase(
        self,
        file_paths: list[str],
        language: str
    ) -> dict[str, Any]:
        """Analyze existing codebase.

        Args:
            file_paths: List of file paths to analyze
            language: Programming language

        Returns:
            Codebase analysis result
        """
        self._log.debug("analyzing_codebase", files=len(file_paths))

        analysis = {
            "files_analyzed": [],
            "patterns_detected": [],
            "dependencies": [],
            "complexity_metrics": {},
        }

        for file_path in file_paths:
            try:
                # Read file content
                result = await self._skill_invoker.invoke(
                    skill_id="file_read",
                    parameters={"path": file_path},
                    agent_id=self.agent_id
                )
                content = result.get("content", "")

                # Analyze code structure
                code_analysis = await self._skill_invoker.invoke(
                    skill_id="code_analysis",
                    parameters={
                        "code": content,
                        "language": language,
                        "analysis_type": "structure"
                    },
                    agent_id=self.agent_id
                )

                analysis["files_analyzed"].append({
                    "path": file_path,
                    "metrics": code_analysis.get("metrics", {})
                })

                # Extract patterns
                patterns = code_analysis.get("patterns", [])
                analysis["patterns_detected"].extend(patterns)

            except Exception as e:
                self._log.warning("file_analysis_failed", path=file_path, error=str(e))

        self._log.debug("codebase_analysis_completed", files=len(analysis["files_analyzed"]))
        return analysis

    async def _generate_code(
        self,
        specification: str,
        language: str,
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """Generate code from specification.

        Args:
            specification: Code specification
            language: Target language
            context: Additional context

        Returns:
            Generated code
        """
        self._log.debug("generating_code", language=language)

        # Use code_generate skill
        result = await self._skill_invoker.invoke(
            skill_id="code_generate",
            parameters={
                "specification": specification,
                "language": language,
                "context": context,
                "style_guide": context.get("style_guide", "pep8" if language == "python" else "default")
            },
            agent_id=self.agent_id
        )

        code = result.get("code", "")

        return {
            "code": code,
            "language": language,
            "file_extension": self._get_file_extension(language),
            "explanation": result.get("explanation", ""),
            "dependencies": result.get("dependencies", []),
        }

    async def _analyze_code(
        self,
        code: str,
        language: str
    ) -> dict[str, Any]:
        """Analyze code for issues and improvements.

        Args:
            code: Code to analyze
            language: Programming language

        Returns:
            Analysis result
        """
        self._log.debug("analyzing_code")

        result = await self._skill_invoker.invoke(
            skill_id="code_analysis",
            parameters={
                "code": code,
                "language": language,
                "analysis_type": "full"
            },
            agent_id=self.agent_id
        )

        return {
            "issues": result.get("issues", []),
            "metrics": result.get("metrics", {}),
            "suggestions": result.get("suggestions", []),
            "security_concerns": result.get("security_concerns", []),
        }

    async def _refactor_code(
        self,
        code: str,
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """Refactor code for improvement.

        Args:
            code: Code to refactor
            context: Refactoring context

        Returns:
            Refactored code
        """
        self._log.debug("refactoring_code")

        refactoring_goals = context.get("goals", ["improve_readability"])

        # First analyze the code
        analysis = await self._analyze_code(code, context.get("language", "python"))

        # Generate refactored version
        result = await self._skill_invoker.invoke(
            skill_id="code_generate",
            parameters={
                "specification": f"Refactor this code to achieve: {', '.join(refactoring_goals)}",
                "language": context.get("language", "python"),
                "context": {"original_code": code, "issues": analysis["issues"]},
                "task": "refactor"
            },
            agent_id=self.agent_id
        )

        return {
            "original_code": code,
            "refactored_code": result.get("code", ""),
            "changes_made": result.get("changes", []),
            "improvements": analysis["suggestions"],
        }

    async def _generate_documentation(
        self,
        code: str,
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """Generate documentation for code.

        Args:
            code: Code to document
            context: Documentation context

        Returns:
            Generated documentation
        """
        self._log.debug("generating_documentation")

        doc_type = context.get("doc_type", "docstring")

        # Analyze code structure first
        analysis = await self._analyze_code(code, context.get("language", "python"))

        documentation = {
            "doc_type": doc_type,
            "module_doc": f'\"\"\"\n{context.get("description", "Module description")}\n\nFunctions:\n{self._format_function_docs(analysis.get("functions", []))}\n\"\"\"',
            "function_docs": [],
            "readme": self._generate_readme(analysis, context),
        }

        return documentation

    async def _review_code(
        self,
        code: str,
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """Review code for quality and issues.

        Args:
            code: Code to review
            context: Review context

        Returns:
            Review result
        """
        self._log.debug("reviewing_code")

        analysis = await self._analyze_code(code, context.get("language", "python"))

        review = {
            "overall_score": self._calculate_code_score(analysis),
            "issues": analysis["issues"],
            "security_review": analysis.get("security_concerns", []),
            "recommendations": analysis["suggestions"],
            "approval_status": "approved" if not analysis["issues"] else "changes_requested",
        }

        return review

    async def _review_code_result(
        self,
        result: dict[str, Any],
        language: str
    ) -> dict[str, Any]:
        """Review generated code result.

        Args:
            result: Code generation result
            language: Programming language

        Returns:
            Review result
        """
        code = result.get("code", "")
        return await self._review_code(code, {"language": language})

    async def _generate_tests(
        self,
        result: dict[str, Any],
        language: str
    ) -> dict[str, Any]:
        """Generate tests for code.

        Args:
            result: Code generation result
            language: Programming language

        Returns:
            Generated tests
        """
        self._log.debug("generating_tests")

        code = result.get("code", "")

        test_result = await self._skill_invoker.invoke(
            skill_id="test_generate",
            parameters={
                "code": code,
                "language": language,
                "framework": "pytest" if language == "python" else "jest"
            },
            agent_id=self.agent_id
        )

        return {
            "test_code": test_result.get("tests", ""),
            "test_cases": test_result.get("test_cases", []),
            "coverage_estimate": test_result.get("estimated_coverage", 0.0),
        }

    async def _finalize_output(
        self,
        result: dict[str, Any],
        task_type: CodingTaskType
    ) -> dict[str, Any]:
        """Finalize output based on task type.

        Args:
            result: Task result
            task_type: Type of task

        Returns:
            Finalized output
        """
        return {
            "task_type": task_type.name.lower(),
            "content": result,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _get_file_extension(self, language: str) -> str:
        """Get file extension for language."""
        extensions = {
            "python": ".py",
            "javascript": ".js",
            "typescript": ".ts",
            "java": ".java",
            "go": ".go",
            "rust": ".rs",
            "cpp": ".cpp",
            "c": ".c",
            "ruby": ".rb",
        }
        return extensions.get(language.lower(), ".txt")

    def _count_lines(self, result: dict[str, Any]) -> int:
        """Count lines of code in result."""
        code = ""
        if isinstance(result, dict):
            code = result.get("code", "")
        return len(code.splitlines()) if code else 0

    def _format_function_docs(self, functions: list[dict]) -> str:
        """Format function documentation."""
        docs = []
        for func in functions:
            docs.append(f"    {func.get('name', 'unknown')}: {func.get('description', 'No description')}")
        return "\n".join(docs) if docs else "    (No functions documented)"

    def _generate_readme(self, analysis: dict, context: dict) -> str:
        """Generate README content."""
        lines = [
            f"# {context.get('project_name', 'Project')}",
            "",
            context.get("description", "Project description"),
            "",
            "## Overview",
            f"This project contains {len(analysis.get('files', []))} files.",
            "",
            "## Installation",
            "```bash",
            "pip install -r requirements.txt",
            "```",
            "",
            "## Usage",
            "See individual module documentation.",
        ]
        return "\n".join(lines)

    def _calculate_code_score(self, analysis: dict) -> float:
        """Calculate overall code quality score."""
        issues = len(analysis.get("issues", []))
        if issues == 0:
            return 1.0
        elif issues < 5:
            return 0.8
        elif issues < 10:
            return 0.6
        else:
            return 0.4

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._log.info("coding_agent_cleaning_up")
        await self._skill_invoker.cleanup()
        self._coding_state.clear()
        self._log.info("coding_agent_cleaned_up")

    def to_dict(self) -> dict[str, Any]:
        """Convert agent to dictionary representation."""
        base_dict = super().to_dict()
        base_dict["coding_state"] = self._coding_state
        return base_dict

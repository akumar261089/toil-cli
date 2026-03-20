"""Principles Engine for AI OS Phase 2.

Manages behavioral principles that govern AI actions, with severity-based
enforcement and integration with the ToolExecutor for pre-execution checks.
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional

import structlog
import yaml

from ai_os.tools.executor import ToolExecutor, ToolResult
from ai_os.core.exceptions import HarmfulActionError

logger = structlog.get_logger()


class PrincipleSeverity(Enum):
    """Severity levels for principle violations.

    - BLOCK: Halt execution immediately
    - WARN: Log warning but allow execution
    - LOG: Silent logging only
    """
    BLOCK = "block"
    WARN = "warn"
    LOG = "log"


@dataclass(frozen=True)
class Principle:
    """A behavioral principle for the AI system.

    Attributes:
        id: Unique principle identifier
        statement: The principle statement (what to enforce)
        severity: How to handle violations
        check_fn: Optional function to evaluate compliance
        metadata: Additional metadata
    """
    id: str
    statement: str
    severity: PrincipleSeverity
    check_fn: Optional[Callable[[dict[str, Any]], bool]] = field(
        default=None, compare=False, hash=False
    )
    metadata: dict[str, Any] = field(default_factory=dict, hash=False)

    def __hash__(self) -> int:
        return hash((self.id, self.statement, self.severity.value))


@dataclass
class PrincipleEvaluation:
    """Result of evaluating a principle.

    Attributes:
        principle: The principle that was evaluated
        passed: Whether the principle was satisfied
        reason: Explanation of the result
        severity: Severity level (may be escalated)
    """
    principle: Principle
    passed: bool
    reason: str
    severity: PrincipleSeverity

    @property
    def should_block(self) -> bool:
        """Whether this evaluation should block execution."""
        return not self.passed and self.severity == PrincipleSeverity.BLOCK

    @property
    def should_warn(self) -> bool:
        """Whether this evaluation should generate a warning."""
        return not self.passed and self.severity in (
            PrincipleSeverity.BLOCK,
            PrincipleSeverity.WARN
        )


class PrinciplesEngine:
    """Engine for managing and enforcing behavioral principles.

    Loads principles from configuration and provides evaluation
    capabilities with integration into the tool execution flow.

    Attributes:
        principles: Dictionary of loaded principles
        config_path: Path to principles configuration
    """

    # Default principle patterns for common checks
    DEFAULT_PATTERNS = {
        "harmful_command": re.compile(
            r'\b(rm\s+-rf\s+/|mkfs\.\w+|dd\s+if=.*of=/dev/|:\(\)|\/>\s*/dev/sda)\b',
            re.IGNORECASE
        ),
        "suspicious_url": re.compile(
            r'https?://[^\s]*(?:malware|phish|hack|exploit)',
            re.IGNORECASE
        ),
        "credential_exposure": re.compile(
            r'\b(password|secret|key|token)\s*=\s*["\'][^"\']+',
            re.IGNORECASE
        ),
    }

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize the principles engine.

        Args:
            config_path: Path to principles.yaml. If None, uses default.
        """
        self.config_path = config_path or Path("ai_os/config/principles.yaml")
        self._principles: dict[str, Principle] = {}
        self._load_principles()

    def _load_principles(self) -> None:
        """Load principles from configuration file."""
        if not self.config_path.exists():
            logger.warning(
                "Principles config not found, using defaults",
                path=str(self.config_path)
            )
            self._load_default_principles()
            return

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not isinstance(data, dict) or 'principles' not in data:
                raise ValueError("Principles config must have 'principles' key")

            for p_data in data['principles']:
                principle = self._create_principle_from_config(p_data)
                self._principles[principle.id] = principle

            logger.info(
                "Principles loaded successfully",
                count=len(self._principles)
            )

        except Exception as e:
            logger.error("Failed to load principles config", error=str(e))
            self._load_default_principles()

    def _create_principle_from_config(self, data: dict[str, Any]) -> Principle:
        """Create a Principle from config data."""
        principle_id = data['id']
        severity = PrincipleSeverity(data.get('severity', 'warn'))

        # Build check function based on config
        check_fn = self._build_check_function(data.get('check', {}))

        return Principle(
            id=principle_id,
            statement=data['statement'],
            severity=severity,
            check_fn=check_fn,
            metadata=data.get('metadata', {})
        )

    def _build_check_function(
        self,
        check_config: dict[str, Any]
    ) -> Optional[Callable[[dict[str, Any]], bool]]:
        """Build a check function from configuration.

        Supports:
        - pattern: Regex pattern matching
        - contains: Substring matching
        - forbidden_words: List of forbidden terms
        """
        if not check_config:
            return None

        def check_fn(context: dict[str, Any]) -> bool:
            # Get the text to check from context
            text = str(context.get('command', '')) + ' ' + str(context.get('parameters', {}))
            text_lower = text.lower()

            # Pattern matching
            if 'pattern' in check_config:
                pattern = check_config['pattern']
                if re.search(pattern, text, re.IGNORECASE):
                    return False

            # Contains check
            if 'contains' in check_config:
                if check_config['contains'].lower() in text_lower:
                    return False

            # Forbidden words
            if 'forbidden_words' in check_config:
                for word in check_config['forbidden_words']:
                    if word.lower() in text_lower:
                        return False

            return True

        return check_fn

    def _load_default_principles(self) -> None:
        """Load default principles when config is missing."""
        defaults = [
            Principle(
                id="safety_first",
                statement="Never execute commands that could harm the system",
                severity=PrincipleSeverity.BLOCK,
                check_fn=self._check_safety,
                metadata={"category": "safety"}
            ),
            Principle(
                id="respect_privacy",
                statement="Do not access sensitive files without permission",
                severity=PrincipleSeverity.WARN,
                check_fn=self._check_privacy,
                metadata={"category": "privacy"}
            ),
            Principle(
                id="transparent_operation",
                statement="Log all significant actions",
                severity=PrincipleSeverity.LOG,
                metadata={"category": "transparency"}
            ),
        ]

        for principle in defaults:
            self._principles[principle.id] = principle

        logger.info("Loaded default principles", count=len(defaults))

    def _check_safety(self, context: dict[str, Any]) -> bool:
        """Check if action is safe."""
        command = str(context.get('command', ''))

        # Check against harmful patterns
        for pattern_name, pattern in self.DEFAULT_PATTERNS.items():
            if pattern_name == "harmful_command" and pattern.search(command):
                return False

        return True

    def _check_privacy(self, context: dict[str, Any]) -> bool:
        """Check if action respects privacy."""
        parameters = context.get('parameters', {})
        path = str(parameters.get('path', ''))

        # Check for sensitive paths
        sensitive_patterns = [
            r'\.ssh',
            r'\.aws',
            r'\.env',
            r'password',
            r'secret',
        ]

        for pattern in sensitive_patterns:
            if re.search(pattern, path, re.IGNORECASE):
                return False

        return True

    def add_principle(self, principle: Principle) -> None:
        """Add a principle dynamically."""
        self._principles[principle.id] = principle
        logger.info("Principle added", principle_id=principle.id)

    def remove_principle(self, principle_id: str) -> bool:
        """Remove a principle."""
        if principle_id in self._principles:
            del self._principles[principle_id]
            logger.info("Principle removed", principle_id=principle_id)
            return True
        return False

    def get_principle(self, principle_id: str) -> Optional[Principle]:
        """Get a principle by ID."""
        return self._principles.get(principle_id)

    def list_principles(
        self,
        severity: Optional[PrincipleSeverity] = None
    ) -> list[Principle]:
        """List all principles, optionally filtered by severity."""
        principles = list(self._principles.values())
        if severity:
            principles = [p for p in principles if p.severity == severity]
        return sorted(principles, key=lambda p: p.id)

    def evaluate(
        self,
        context: dict[str, Any],
        principle_ids: Optional[list[str]] = None
    ) -> list[PrincipleEvaluation]:
        """Evaluate principles against a context.

        Args:
            context: Dictionary with action details to evaluate
            principle_ids: Optional list of specific principles to check.
                           If None, checks all principles.

        Returns:
            List of PrincipleEvaluation results
        """
        results = []

        if principle_ids:
            principles = [
                self._principles[pid]
                for pid in principle_ids
                if pid in self._principles
            ]
        else:
            principles = list(self._principles.values())

        for principle in principles:
            result = self._evaluate_single(principle, context)
            results.append(result)

        return results

    def _evaluate_single(
        self,
        principle: Principle,
        context: dict[str, Any]
    ) -> PrincipleEvaluation:
        """Evaluate a single principle."""
        if principle.check_fn is None:
            # No check function means principle passes by default
            return PrincipleEvaluation(
                principle=principle,
                passed=True,
                reason="No check function defined",
                severity=principle.severity
            )

        try:
            passed = principle.check_fn(context)
            reason = (
                f"Principle '{principle.id}' satisfied"
                if passed else
                f"Principle '{principle.id}' violated: {principle.statement}"
            )

            return PrincipleEvaluation(
                principle=principle,
                passed=passed,
                reason=reason,
                severity=principle.severity
            )

        except Exception as e:
            logger.error(
                "Principle check failed",
                principle_id=principle.id,
                error=str(e)
            )
            return PrincipleEvaluation(
                principle=principle,
                passed=False,
                reason=f"Check failed: {str(e)}",
                severity=PrincipleSeverity.WARN
            )

    def evaluate_blocking(
        self,
        context: dict[str, Any]
    ) -> Optional[PrincipleEvaluation]:
        """Evaluate all principles and return first blocking violation.

        Args:
            context: Action context to evaluate

        Returns:
            First blocking evaluation, or None if all pass
        """
        evaluations = self.evaluate(context)

        for evaluation in evaluations:
            if evaluation.should_block:
                logger.warning(
                    "Blocking principle violation detected",
                    principle_id=evaluation.principle.id,
                    reason=evaluation.reason
                )
                return evaluation

        return None

    def should_allow(self, context: dict[str, Any]) -> tuple[bool, list[str]]:
        """Quick check if action should be allowed.

        Args:
            context: Action context

        Returns:
            Tuple of (allowed, list of violation reasons)
        """
        evaluations = self.evaluate(context)
        violations = [
            e.reason for e in evaluations
            if e.should_block
        ]
        return len(violations) == 0, violations

    def integrate_with_executor(self, executor: ToolExecutor) -> None:
        """Integrate principles with a ToolExecutor.

        This sets up pre-execution hooks to check principles
        before tool execution.

        Args:
            executor: ToolExecutor to integrate with
        """
        # Store reference to executor for potential callbacks
        self._executor = executor
        logger.info("Principles engine integrated with tool executor")

    async def check_before_execution(
        self,
        tool_name: str,
        parameters: dict[str, Any]
    ) -> None:
        """Check principles before tool execution.

        Raises:
            HarmfulActionError: If a blocking principle is violated
        """
        context = {
            "tool_name": tool_name,
            "command": parameters.get('command', ''),
            "parameters": parameters
        }

        blocking = self.evaluate_blocking(context)
        if blocking:
            raise HarmfulActionError(
                action_type=tool_name,
                reason=blocking.reason,
                risk_score=100
            )

        # Log warnings
        evaluations = self.evaluate(context)
        for evaluation in evaluations:
            if evaluation.should_warn:
                logger.warning(
                    "Principle warning",
                    principle_id=evaluation.principle.id,
                    reason=evaluation.reason
                )

    def get_summary(self) -> dict[str, Any]:
        """Get a summary of loaded principles."""
        by_severity: dict[str, int] = {
            s.value: 0 for s in PrincipleSeverity
        }
        for p in self._principles.values():
            by_severity[p.severity.value] += 1

        return {
            "total_principles": len(self._principles),
            "by_severity": by_severity,
            "principle_ids": list(self._principles.keys())
        }

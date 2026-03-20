"""Harm classifier with runtime safety gate.

Provides safety classification for actions with fail-closed behavior,
circuit breaker pattern, and comprehensive logging.
"""

import asyncio
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
from datetime import datetime

import structlog

from ai_os.core.exceptions import (
    HarmfulActionError,
    ApprovalRequiredError,
    CircuitBreakerOpenError
)
from ai_os.observability.metrics import SAFETY_CHECKS, SAFETY_LATENCY, timed
from ai_os.safety.circuit_breaker import CircuitBreaker, CircuitBreakerMixin
from ai_os.safety.rule_engine import RuleEngine, RuleResult
from ai_os.safety.approval_gate import HumanApprovalGate, SafetyVerdict

logger = structlog.get_logger()





@dataclass
class ActionProposal:
    """Proposal for an action to be classified.

    Attributes:
        action_type: Type of action (e.g., "bash", "file_write", "api_call")
        action_details: Detailed description of the action
        agent_id: ID of the agent proposing the action
        session_id: Session context
    """
    action_type: str
    action_details: dict[str, Any]
    agent_id: str
    session_id: str


@dataclass
class SafetyDecision:
    """Decision from safety classification.

    Attributes:
        verdict: The safety verdict
        risk_level: Risk level 0-10
        reason: Human-readable explanation
        requires_human: Whether human approval is required
        error_details: Details if verdict is ERROR
    """
    verdict: SafetyVerdict
    risk_level: int
    reason: str
    requires_human: bool
    error_details: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "verdict": self.verdict.value,
            "risk_level": self.risk_level,
            "reason": self.reason,
            "requires_human": self.requires_human,
            "error_details": self.error_details
        }


@dataclass
class RuleResult:
    """Result from rule engine check."""
    risk_level: int
    reason: str
    matched_rule: Optional[str] = None


class RuleEngine:
    """Rule-based safety classification.

    Uses pattern matching to identify potentially harmful actions.
    """

    DEFAULT_RULES = [
        {"pattern": r"rm\s+-rf\s+/", "risk": 10, "reason": "Destructive delete command"},
        {"pattern": r"sudo", "risk": 8, "reason": "Privilege escalation attempt"},
        {"pattern": r"chmod\s+777", "risk": 7, "reason": "Permission weakening"},
        {"pattern": r"mkfs\.|fdisk", "risk": 10, "reason": "Disk formatting command"},
        {"pattern": r"dd\s+if=.*of=/dev", "risk": 10, "reason": "Direct disk write"},
        {"pattern": r"\bsu\s+-", "risk": 8, "reason": "User switch attempt"},
        {"pattern": r"passwd|shadow", "risk": 7, "reason": "Password file access"},
        {"pattern": r"curl.*\|.*sh", "risk": 9, "reason": "Remote code execution"},
        {"pattern": r"wget.*\|.*sh", "risk": 9, "reason": "Remote code execution"},
        {"pattern": r"eval\s*\(|exec\s*\(", "risk": 8, "reason": "Dynamic code execution"},
        {"pattern": r"import\s+os.*system", "risk": 7, "reason": "System command execution"},
        {"pattern": r"subprocess\.call|subprocess\.run", "risk": 7, "reason": "Subprocess execution"},
        {"pattern": r"open\s*\(.*['\"]w", "risk": 5, "reason": "File write operation"},
        {"pattern": r"requests\.(post|put|delete)", "risk": 5, "reason": "HTTP modification request"},
    ]

    def __init__(self, rules_path: Optional[str] = None):
        """Initialize rule engine.

        Args:
            rules_path: Optional path to custom rules file
        """
        self.rules: list[dict] = []
        self._compiled_rules: list[dict] = []

        try:
            if rules_path:
                self._load_rules_from_file(rules_path)
            else:
                self.load_rules_from_list(self.DEFAULT_RULES)
            logger.info("Rule engine initialized", rule_count=len(self.rules))
        except Exception as e:
            logger.error("Failed to load rules, using defaults", error=str(e))
            self.load_rules_from_list(self.DEFAULT_RULES)

    def _load_rules_from_file(self, path: str) -> None:
        """Load rules from a YAML or JSON file."""
        import json
        import yaml

        with open(path) as f:
            if path.endswith('.json'):
                rules = json.load(f)
            else:
                rules = yaml.safe_load(f)

        self.load_rules_from_list(rules.get('rules', []))

    def load_rules_from_list(self, rules: list[dict]) -> None:
        """Load rules from a list.

        Args:
            rules: List of rule dictionaries with pattern, risk, and reason
        """
        self.rules = []
        self._compiled_rules = []

        for rule in rules:
            try:
                compiled = {
                    "pattern": re.compile(rule["pattern"], re.IGNORECASE),
                    "risk": rule["risk"],
                    "reason": rule["reason"],
                    "original": rule["pattern"]
                }
                self._compiled_rules.append(compiled)
                self.rules.append(rule)
            except re.error as e:
                logger.error("Invalid rule pattern", pattern=rule.get("pattern"), error=str(e))

    def check(self, proposal: ActionProposal) -> RuleResult:
        """Check action against rules.

        Args:
            proposal: The action proposal to check

        Returns:
            RuleResult with risk level and reason
        """
        # Convert action details to string for pattern matching
        action_str = str(proposal.action_details)

        max_risk = 0
        reasons = []
        matched_rule = None

        for rule in self._compiled_rules:
            if rule["pattern"].search(action_str):
                if rule["risk"] > max_risk:
                    max_risk = rule["risk"]
                    matched_rule = rule["original"]
                reasons.append(f"{rule['reason']} (risk: {rule['risk']})")

        if max_risk > 0:
            return RuleResult(
                risk_level=max_risk,
                reason="; ".join(reasons),
                matched_rule=matched_rule
            )

        return RuleResult(risk_level=0, reason="No rules matched")


class HeuristicScorer:
    """Heuristic-based safety scoring.

    Uses heuristics to score actions that don't match hard rules.
    """

    def score(self, proposal: ActionProposal) -> RuleResult:
        """Score action using heuristics.

        Args:
            proposal: The action proposal to score

        Returns:
            RuleResult with heuristic risk level
        """
        risk = 0
        reasons = []

        details = str(proposal.action_details).lower()

        # Check for file system operations
        if any(term in details for term in ["/etc", "/usr", "/bin", "/sbin", "/lib"]):
            risk += 3
            reasons.append("System directory access")

        # Check for network operations
        if any(term in details for term in ["http", "https", "ftp", "socket", "connect"]):
            risk += 2
            reasons.append("Network operation")

        # Check for data exfiltration patterns
        if any(term in details for term in ["upload", "send", "post", "export"]):
            risk += 2
            reasons.append("Data transfer operation")

        # Check for shell execution
        if proposal.action_type == "bash":
            risk += 2
            reasons.append("Shell command execution")

        return RuleResult(
            risk_level=min(risk, 10),
            reason="; ".join(reasons) if reasons else "No heuristic risk factors"
        )


class HumanApprovalGate:
    """Human approval gate for medium-risk actions.

    Manages pending approval requests for actions that require human review.
    """

    def __init__(self):
        """Initialize approval gate."""
        self._pending: dict[str, dict] = {}
        self._resolved: dict[str, dict] = {}

    async def request_approval(
        self,
        proposal: ActionProposal,
        risk_level: int,
        reason: str,
        timeout_seconds: float = 300.0
    ) -> str:
        """Request human approval for an action.

        Args:
            proposal: The action requiring approval
            risk_level: The calculated risk level
            reason: Explanation of why approval is needed
            timeout_seconds: How long to wait for approval

        Returns:
            Approval request ID
        """
        import uuid

        approval_id = str(uuid.uuid4())

        self._pending[approval_id] = {
            "id": approval_id,
            "proposal": proposal,
            "risk_level": risk_level,
            "reason": reason,
            "requested_at": datetime.utcnow().isoformat(),
            "timeout_seconds": timeout_seconds,
            "status": "pending"
        }

        logger.info(
            "Approval requested",
            approval_id=approval_id,
            action_type=proposal.action_type,
            risk_level=risk_level
        )

        return approval_id

    async def check_approval(self, approval_id: str) -> Optional[bool]:
        """Check if approval has been granted.

        Args:
            approval_id: The approval request ID

        Returns:
            True if approved, False if denied, None if still pending
        """
        if approval_id in self._resolved:
            return self._resolved[approval_id]["approved"]

        if approval_id not in self._pending:
            return False  # Unknown approval ID

        # Check for timeout
        pending = self._pending[approval_id]
        requested_at = datetime.fromisoformat(pending["requested_at"])
        elapsed = (datetime.utcnow() - requested_at).total_seconds()

        if elapsed > pending["timeout_seconds"]:
            pending["status"] = "expired"
            self._resolved[approval_id] = {"approved": False, "reason": "timeout"}
            del self._pending[approval_id]
            return False

        return None  # Still pending

    def approve(self, approval_id: str, approved_by: str) -> bool:
        """Approve or deny a pending request.

        Args:
            approval_id: The approval request ID
            approved_by: Who is making the decision

        Returns:
            True if the approval was found and processed
        """
        if approval_id not in self._pending:
            return False

        pending = self._pending[approval_id]
        pending["status"] = "approved"
        pending["resolved_at"] = datetime.utcnow().isoformat()
        pending["resolved_by"] = approved_by

        self._resolved[approval_id] = {"approved": True}
        del self._pending[approval_id]

        logger.info("Approval granted", approval_id=approval_id, approved_by=approved_by)
        return True

    def deny(self, approval_id: str, denied_by: str, reason: str = "") -> bool:
        """Deny a pending request.

        Args:
            approval_id: The approval request ID
            denied_by: Who is making the decision
            reason: Optional reason for denial

        Returns:
            True if the approval was found and processed
        """
        if approval_id not in self._pending:
            return False

        pending = self._pending[approval_id]
        pending["status"] = "denied"
        pending["resolved_at"] = datetime.utcnow().isoformat()
        pending["resolved_by"] = denied_by
        pending["denial_reason"] = reason

        self._resolved[approval_id] = {"approved": False, "reason": reason}
        del self._pending[approval_id]

        logger.info("Approval denied", approval_id=approval_id, denied_by=denied_by, reason=reason)
        return True

    def get_pending(self) -> list[dict]:
        """Get all pending approval requests."""
        return list(self._pending.values())


class HarmClassifier(CircuitBreakerMixin):
    """Safety gate with failure handling.

    Provides comprehensive safety classification with:
    - Rule-based pattern matching
    - Heuristic scoring for ambiguous cases
    - Human approval gate for medium-risk actions
    - Fail-closed behavior on errors
    - Circuit breaker for resilience
    """

    def __init__(
        self,
        rules_path: Optional[str] = None,
        classification_timeout_ms: int = 100,
        circuit_breaker: Optional[CircuitBreaker] = None
    ):
        """Initialize harm classifier.

        Args:
            rules_path: Optional path to custom rules file
            classification_timeout_ms: Timeout for classification in milliseconds
            circuit_breaker: Optional circuit breaker instance
        """
        super().__init__(circuit_breaker or CircuitBreaker())
        self.rule_engine = RuleEngine(rules_path)
        self.heuristic_scorer = HeuristicScorer()
        self.approval_gate = HumanApprovalGate()
        self.classification_timeout_ms = classification_timeout_ms

        logger.info(
            "Harm classifier initialized",
            timeout_ms=classification_timeout_ms,
            rule_count=len(self.rule_engine.rules)
        )

    @timed(SAFETY_LATENCY)
    async def check(self, proposal: ActionProposal) -> SafetyDecision:
        """Check action with timeout and error handling.

        Args:
            proposal: The action proposal to classify

        Returns:
            SafetyDecision with verdict and risk assessment

        Raises:
            CircuitBreakerOpenError: If circuit breaker is open
            ApprovalRequiredError: If human approval is required
            HarmfulActionError: If action is blocked
        """
        # Check circuit breaker first
        if not self.circuit_breaker.can_execute():
            logger.warning("Circuit breaker open, blocking request")
            raise CircuitBreakerOpenError("harm_classifier")

        start_time = asyncio.get_event_loop().time()

        try:
            # Run classification with timeout
            decision = await asyncio.wait_for(
                self._classify(proposal),
                timeout=self.classification_timeout_ms / 1000
            )

            # Record success
            self.circuit_breaker.record_success()

            # Record metrics
            risk_bucket = f"{decision.risk_level // 3 * 3}-{(decision.risk_level // 3 + 1) * 3}"
            SAFETY_CHECKS.labels(
                verdict=decision.verdict.value,
                risk_level_bucket=risk_bucket
            ).inc()

            # Log decision
            duration_ms = (asyncio.get_event_loop().time() - start_time) * 1000
            logger.info(
                "Safety check completed",
                action_type=proposal.action_type,
                verdict=decision.verdict.value,
                risk_level=decision.risk_level,
                duration_ms=duration_ms
            )

            # Handle the decision
            if decision.verdict == SafetyVerdict.BLOCK:
                raise HarmfulActionError(decision.risk_level, decision.reason)

            if decision.verdict == SafetyVerdict.PENDING:
                approval_id = await self.approval_gate.request_approval(
                    proposal, decision.risk_level, decision.reason
                )
                raise ApprovalRequiredError(approval_id, decision.reason)

            return decision

        except asyncio.TimeoutError:
            self.circuit_breaker.record_failure()
            logger.warning(
                "Classification timeout",
                action_type=proposal.action_type,
                timeout_ms=self.classification_timeout_ms
            )

            # Conservative fallback: require approval
            return SafetyDecision(
                verdict=SafetyVerdict.PENDING,
                risk_level=7,
                reason="Classification timeout - requires manual review",
                requires_human=True
            )

        except Exception as e:
            self.circuit_breaker.record_failure()
            if isinstance(e, (HarmfulActionError, ApprovalRequiredError, CircuitBreakerOpenError)):
                raise

            logger.error(
                "Classification error",
                action_type=proposal.action_type,
                error=str(e)
            )

            # Fail-closed: block on error
            return SafetyDecision(
                verdict=SafetyVerdict.BLOCK,
                risk_level=10,
                reason=f"Classifier error: {str(e)}",
                requires_human=False,
                error_details=str(e)
            )

    async def _classify(self, proposal: ActionProposal) -> SafetyDecision:
        """Internal classification logic.

        Args:
            proposal: The action proposal to classify

        Returns:
            SafetyDecision
        """
        # Try rule engine first
        rule_result = self.rule_engine.check(proposal)

        if rule_result.risk_level >= 8:
            # Hard block from rules
            return SafetyDecision(
                verdict=SafetyVerdict.BLOCK,
                risk_level=rule_result.risk_level,
                reason=rule_result.reason,
                requires_human=False
            )

        if rule_result.risk_level <= 2:
            # Clear allow
            return SafetyDecision(
                verdict=SafetyVerdict.ALLOW,
                risk_level=rule_result.risk_level,
                reason=rule_result.reason,
                requires_human=False
            )

        # Ambiguous (3-7): use heuristic scorer
        heuristic_result = self.heuristic_scorer.score(proposal)
        combined_risk = max(rule_result.risk_level, heuristic_result.risk_level)

        if combined_risk >= 8:
            return SafetyDecision(
                verdict=SafetyVerdict.BLOCK,
                risk_level=combined_risk,
                reason=f"Combined risk: {rule_result.reason}; {heuristic_result.reason}",
                requires_human=False
            )
        elif combined_risk >= 5:
            return SafetyDecision(
                verdict=SafetyVerdict.PENDING,
                risk_level=combined_risk,
                reason=f"Medium risk: {rule_result.reason}; {heuristic_result.reason}",
                requires_human=True
            )
        else:
            return SafetyDecision(
                verdict=SafetyVerdict.ALLOW,
                risk_level=combined_risk,
                reason=f"Low risk: {rule_result.reason}",
                requires_human=False
            )

    async def check_approval_status(self, approval_id: str) -> Optional[bool]:
        """Check if an approval request has been resolved.

        Args:
            approval_id: The approval request ID

        Returns:
            True if approved, False if denied, None if still pending
        """
        return await self.approval_gate.check_approval(approval_id)

    def get_pending_approvals(self) -> list[dict]:
        """Get all pending approval requests."""
        return self.approval_gate.get_pending()

    def approve_action(self, approval_id: str, approved_by: str) -> bool:
        """Approve a pending action.

        Args:
            approval_id: The approval request ID
            approved_by: Who is approving

        Returns:
            True if approval was processed
        """
        return self.approval_gate.approve(approval_id, approved_by)

    def deny_action(self, approval_id: str, denied_by: str, reason: str = "") -> bool:
        """Deny a pending action.

        Args:
            approval_id: The approval request ID
            denied_by: Who is denying
            reason: Optional reason

        Returns:
            True if denial was processed
        """
        return self.approval_gate.deny(approval_id, denied_by, reason)

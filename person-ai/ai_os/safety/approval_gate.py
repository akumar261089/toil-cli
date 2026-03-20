"""Human approval gate for medium-risk actions.
 
Manages pending approval requests for actions that require human review.
"""
 
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class SafetyVerdict(Enum):
    """Safety check verdicts."""
    ALLOW = "allow"
    BLOCK = "block"
    PENDING = "pending"  # Requires human approval
    ERROR = "error"      # Classifier failure


class HumanApprovalGate:
    """Human approval gate for medium-risk actions.

    Manages pending approval requests for actions that require human review.
    """

    def __init__(self):
        """Initialize approval gate."""
        self._pending: Dict[str, Dict] = {}
        self._resolved: Dict[str, Dict] = {}

    async def request_approval(
        self,
        proposal: Any,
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

        # In a real implementation, we would log this
        # For now, we'll just return the ID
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

        # In a real implementation, we would log this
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

        # In a real implementation, we would log this
        return True

    def get_pending(self) -> List[Dict]:
        """Get all pending approval requests."""
        return list(self._pending.values())
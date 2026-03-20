"""Agent message definitions for inter-agent communication."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
import uuid


class MessageType(Enum):
    """Types of messages that can be exchanged between agents."""
    RESULT_READY = "result_ready"
    REQUEST_ARTIFACT = "request_artifact"
    CONFLICT_REPORT = "conflict_report"
    STATUS_UPDATE = "status_update"
    BROADCAST = "broadcast"


@dataclass
class AgentMessage:
    """Message exchanged between agents in the system.
    
    Attributes:
        id: Unique message ID
        from_agent_id: Sender agent ID
        to_agent_id: Recipient agent ID (None for broadcast)
        type: Message type
        payload: Message content
        ttl_seconds: Time to live in seconds
        created_at: Creation timestamp
        session_id: Session this message belongs to
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    from_agent_id: str = ""
    to_agent_id: Optional[str] = None  # None = broadcast to all
    type: MessageType = MessageType.BROADCAST
    payload: Dict[str, Any] = field(default_factory=dict)
    ttl_seconds: int = 60  # Default 60 seconds TTL
    created_at: datetime = field(default_factory=datetime.utcnow)
    session_id: str = ""

    def is_expired(self) -> bool:
        """Check if the message has expired based on TTL."""
        if self.ttl_seconds <= 0:
            return False
        age = (datetime.utcnow() - self.created_at).total_seconds()
        return age > self.ttl_seconds


# Payload schema definitions for type hints and validation
ResultReadyPayload = Dict[str, Any]  # {
    # "task_id": str,
    # "workspace_key": str,
    # "output_schema": Dict[str, Any],
    # "cost_usd": float
# }

RequestArtifactPayload = Dict[str, Any]  # {
    # "workspace_key": str,
    # "requester_task_id": str,
    # "blocking": bool
# }

ConflictReportPayload = Dict[str, Any]  # {
    # "workspace_key": str,
    # "winner_agent_id": str,
    # "loser_agent_id": str,
    # "resolution": str
# }

StatusUpdatePayload = Dict[str, Any]  # {
    # "task_id": str,
    # "progress_pct": int,
    # "current_step": str,
    # "cost_so_far_usd": float
# }
"""Proposal queue for Phase 6 self-improvement.

Implements ProposalQueue for managing improvement proposals awaiting human review.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import structlog

from ai_os.core.model_router import ModelRouter

logger = structlog.get_logger()


class ProposalStatus(Enum):
    """Status of a proposal."""
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ProposalType(Enum):
    """Type of proposal."""
    NEW_SKILL = "new_skill"
    PRINCIPLE_UPDATE = "principle_update"
    NEW_TOOL = "new_tool"
    SYSTEM_CONFIG = "system_config"


@dataclass
class Proposal:
    """Improvement proposal awaiting human review."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    proposal_type: ProposalType = ProposalType.NEW_SKILL
    status: ProposalStatus = ProposalStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    submitted_by: str = "system"  # Could be "system" or specific agent/component
    payload: Dict[str, Any] = field(default_factory=dict)  # Type-specific data
    review_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None


class ProposalQueue:
    """Manages proposals for system improvements."""
    
    def __init__(self):
        """Initialize proposal queue."""
        self.logger = logger.bind(component="proposal_queue")
        # In-memory storage for now - in reality would use database
        self._proposals: Dict[str, Proposal] = {}
        self._proposal_counter = 0
    
    async def create_proposal(
        self,
        title: str,
        description: str,
        proposal_type: ProposalType,
        payload: Optional[Dict[str, Any]] = None,
        submitted_by: str = "system"
    ) -> Proposal:
        """Create a new proposal.
        
        Args:
            title: Proposal title
            description: Proposal description
            proposal_type: Type of proposal
            payload: Type-specific data
            submitted_by: Who/what submitted the proposal
            
        Returns:
            Created Proposal object
        """
        proposal = Proposal(
            title=title,
            description=description,
            proposal_type=proposal_type,
            payload=payload or {},
            submitted_by=submitted_by,
            status=ProposalStatus.DRAFT
        )
        
        self._proposals[proposal.id] = proposal
        self._proposal_counter += 1
        
        self.logger.info(
            "Proposal created",
            proposal_id=proposal.id,
            title=title,
            type=proposal_type.value,
            submitted_by=submitted_by
        )
        
        return proposal
    
    async def get_proposal(self, proposal_id: str) -> Optional[Proposal]:
        """Get a proposal by ID.
        
        Args:
            proposal_id: ID of proposal to retrieve
            
        Returns:
            Proposal object or None if not found
        """
        return self._proposals.get(proposal_id)
    
    async def update_proposal_status(
        self,
        proposal_id: str,
        status: ProposalStatus,
        reviewed_by: Optional[str] = None,
        review_notes: Optional[str] = None
    ) -> bool:
        """Update proposal status.
        
        Args:
            proposal_id: ID of proposal to update
            status: New status
            reviewed_by: Who reviewed the proposal
            review_notes: Optional review notes
            
        Returns:
            True if proposal was found and updated
        """
        proposal = self._proposals.get(proposal_id)
        if not proposal:
            self.logger.warning(
                "Proposal not found for status update",
                proposal_id=proposal_id
            )
            return False
        
        old_status = proposal.status
        proposal.status = status
        proposal.updated_at = datetime.utcnow()
        if reviewed_by:
            proposal.reviewed_by = reviewed_by
        if review_notes is not None:
            proposal.review_notes = review_notes
        if status in [ProposalStatus.APPROVED, ProposalStatus.REJECTED]:
            proposal.reviewed_at = datetime.utcnow()
        
        self.logger.info(
            "Proposal status updated",
            proposal_id=proposal_id,
            old_status=old_status.value,
            new_status=status.value,
            reviewed_by=reviewed_by
        )
        
        return True
    
    async def list_proposals(
        self,
        status: Optional[ProposalStatus] = None,
        proposal_type: Optional[ProposalType] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Proposal]:
        """List proposals with optional filtering.
        
        Args:
            status: Optional status filter
            proposal_type: Optional type filter
            limit: Maximum number of proposals to return
            offset: Offset for pagination
            
        Returns:
            List of Proposal objects
        """
        proposals = list(self._proposals.values())
        
        # Apply filters
        if status:
            proposals = [p for p in proposals if p.status == status]
        if proposal_type:
            proposals = [p for p in proposals if p.proposal_type == proposal_type]
        
        # Sort by creation date (newest first)
        proposals.sort(key=lambda p: p.created_at, reverse=True)
        
        # Apply pagination
        start = offset
        end = offset + limit
        return proposals[start:end]
    
    async def count_proposals(
        self,
        status: Optional[ProposalStatus] = None,
        proposal_type: Optional[ProposalType] = None
    ) -> int:
        """Count proposals with optional filtering.
        
        Args:
            status: Optional status filter
            proposal_type: Optional type filter
            
        Returns:
            Number of matching proposals
        """
        proposals = list(self._proposals.values())
        
        # Apply filters
        if status:
            proposals = [p for p in proposals if p.status == status]
        if proposal_type:
            proposals = [p for p in proposals if p.proposal_type == proposal_type]
        
        return len(proposals)


# In a real implementation, we would also have:
# - Persistent storage using the database
# - Notification system integration (email, Slack, webhooks)
# - API endpoints for proposal management
# - Automatic proposal generation from reflection system

"""Cognitive Brain module for AI OS Phase 2.

Provides identity management, behavioral principles enforcement,
and reasoning capabilities for the AI OS.
"""

from ai_os.cognitive.identity_engine import (
    IdentityEngine,
    SystemIdentity,
    IdentityComponent,
)

from ai_os.cognitive.principles_engine import (
    PrinciplesEngine,
    Principle,
    PrincipleSeverity,
    PrincipleEvaluation,
)

from ai_os.cognitive.reasoning_engine import (
    ReasoningEngine,
    ReasoningRequest,
    ThoughtStep,
    ReasoningTrace,
    ReasoningStrategyType,
)

__all__ = [
    # Identity
    "IdentityEngine",
    "SystemIdentity",
    "IdentityComponent",
    # Principles
    "PrinciplesEngine",
    "Principle",
    "PrincipleSeverity",
    "PrincipleEvaluation",
    # Reasoning
    "ReasoningEngine",
    "ReasoningRequest",
    "ThoughtStep",
    "ReasoningTrace",
    "ReasoningStrategyType",
]

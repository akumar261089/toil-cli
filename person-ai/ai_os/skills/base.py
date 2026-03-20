"""Skill base classes and data models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
import hashlib
import json
from datetime import datetime
from enum import Enum
from typing import Literal


class SkillStepType(str, Enum):
    """Types of skill steps."""
    MODEL_CALL = "model_call"
    TOOL_CALL = "tool_call"
    SKILL_CALL = "skill_call"


@dataclass
class ModelCallStep:
    """A step that calls a language model."""
    type: Literal[SkillStepType.MODEL_CALL]
    id: str
    model_task_type: str  # e.g., "FAST", "CODING", "REASONING"
    template: str  # Path to template file
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs_to: str = ""  # Where to store the output in the skill's state


@dataclass
class ToolCallStep:
    """A step that calls a tool."""
    type: Literal[SkillStepType.TOOL_CALL]
    id: str
    tool_id: str  # Identifier of the tool to call
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs_to: str = ""  # Where to store the output in the skill's state


@dataclass
class SkillCallStep:
    """A step that calls another skill."""
    type: Literal[SkillStepType.SKILL_CALL]
    id: str
    skill_id: str  # Identifier of the skill to call
    skill_version: str = "latest"
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs_to: str = ""  # Where to store the output in the skill's state


SkillStep = Union[ModelCallStep, ToolCallStep, SkillCallStep]


@dataclass
class SkillSpec:
    """Specification of a skill."""
    skill_id: str
    name: str
    description: str
    version: str
    inputs: Dict[str, Any]  # JSON Schema for inputs
    outputs: Dict[str, Any]  # JSON Schema for outputs
    steps: List[SkillStep]
    tags: List[str] = field(default_factory=list)
    required_permissions: List[str] = field(default_factory=list)
    estimated_cost_usd: float = 0.0
    average_duration_ms: int = 0
    cacheable: bool = True
    composable: bool = True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "steps": [step.__dict__ for step in self.steps],
            "tags": self.tags,
            "required_permissions": self.required_permissions,
            "estimated_cost_usd": self.estimated_cost_usd,
            "average_duration_ms": self.average_duration_ms,
            "cacheable": self.cacheable,
            "composable": self.composable,
        }


@dataclass
class SkillResult:
    """Result of executing a skill."""
    outputs: Dict[str, Any]
    steps_taken: int
    cost_usd: float
    duration_ms: int
    cached: bool = False
    skill_id: str = ""
    skill_version: str = ""


class Skill(ABC):
    """Abstract base class for skills."""

    def __init__(self, spec: SkillSpec):
        self.spec = spec

    @abstractmethod
    async def execute(self, inputs: Dict[str, Any]) -> SkillResult:
        """Execute the skill with given inputs."""
        pass

    @classmethod
    @abstractmethod
    def from_spec(cls, spec: SkillSpec) -> Skill:
        """Create a skill instance from a spec."""
        pass

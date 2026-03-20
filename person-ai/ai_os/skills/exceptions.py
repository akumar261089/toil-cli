"""Skill-related exceptions."""

from __future__ import annotations


class SkillError(Exception):
    """Base exception for skill-related errors."""
    pass


class SkillValidationError(SkillError):
    """Raised when skill input validation fails."""
    pass


class SkillCircularDependencyError(SkillError):
    """Raised when circular skill dependency is detected."""
    pass


class SkillNotFoundError(SkillError):
    """Raised when a requested skill is not found."""
    pass


class SkillExecutionError(SkillError):
    """Raised when skill execution fails."""
    pass
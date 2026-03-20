"""Core exception hierarchy for AI OS.

All exceptions inherit from AIOSError and include error codes for programmatic handling.
"""

from typing import Any


class AIOSError(Exception):
    """Base exception for AI OS.

    All custom exceptions should inherit from this class.
    """

    def __init__(
        self,
        message: str,
        error_code: str,
        details: dict[str, Any] | None = None
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for JSON serialization."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }

    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(error_code={self.error_code!r}, message={self.message!r})"


# =============================================================================
# Safety Errors
# =============================================================================

class SafetyError(AIOSError):
    """Safety gate blocked action."""
    pass


class HarmfulActionError(SafetyError):
    """Action classified as harmful."""

    def __init__(self, risk_level: int, reason: str):
        super().__init__(
            message=f"Action blocked: {reason}",
            error_code="SAFETY_HARMFUL_ACTION",
            details={"risk_level": risk_level, "reason": reason}
        )
        self.risk_level = risk_level


class ApprovalRequiredError(SafetyError):
    """Action requires human approval."""

    def __init__(self, approval_id: str, reason: str):
        super().__init__(
            message=f"Human approval required: {reason}",
            error_code="SAFETY_APPROVAL_REQUIRED",
            details={"approval_id": approval_id, "reason": reason}
        )
        self.approval_id = approval_id


class ApprovalTimeoutError(SafetyError):
    """Human approval request timed out."""

    def __init__(self, approval_id: str, timeout_seconds: float):
        super().__init__(
            message=f"Approval request {approval_id} timed out after {timeout_seconds}s",
            error_code="SAFETY_APPROVAL_TIMEOUT",
            details={"approval_id": approval_id, "timeout_seconds": timeout_seconds}
        )


class CircuitBreakerOpenError(SafetyError):
    """Circuit breaker is open, safety checks unavailable."""

    def __init__(self, service: str = "harm_classifier"):
        super().__init__(
            message=f"Circuit breaker open for {service}",
            error_code="SAFETY_CIRCUIT_OPEN",
            details={"service": service}
        )


# =============================================================================
# Model Errors
# =============================================================================

class ModelError(AIOSError):
    """Model-related error."""
    pass


class ModelUnavailableError(ModelError):
    """Model service unavailable."""

    def __init__(self, model_name: str, reason: str):
        super().__init__(
            message=f"Model {model_name} unavailable: {reason}",
            error_code="MODEL_UNAVAILABLE",
            details={"model": model_name, "reason": reason}
        )


class BudgetExceededError(ModelError):
    """Session budget exceeded."""

    def __init__(self, session_id: str, current: float, limit: float):
        super().__init__(
            message=f"Budget exceeded: ${current:.4f} / ${limit:.4f}",
            error_code="MODEL_BUDGET_EXCEEDED",
            details={"session_id": session_id, "current": current, "limit": limit}
        )


class AllModelsFailedError(ModelError):
    """All model adapters failed."""

    def __init__(self, task_type: str, attempts: int):
        super().__init__(
            message=f"All models failed for task type {task_type} after {attempts} attempts",
            error_code="MODEL_ALL_FAILED",
            details={"task_type": task_type, "attempts": attempts}
        )


class TokenLimitExceededError(ModelError):
    """Token limit exceeded for model."""

    def __init__(self, model: str, tokens: int, limit: int):
        super().__init__(
            message=f"Token limit exceeded: {tokens} > {limit}",
            error_code="MODEL_TOKEN_LIMIT",
            details={"model": model, "tokens": tokens, "limit": limit}
        )


# =============================================================================
# Tool Errors
# =============================================================================

class ToolError(AIOSError):
    """Tool execution error."""
    pass


class ToolTimeoutError(ToolError):
    """Tool execution timed out."""

    def __init__(self, tool_name: str, timeout: float):
        super().__init__(
            message=f"Tool {tool_name} timed out after {timeout}s",
            error_code="TOOL_TIMEOUT",
            details={"tool": tool_name, "timeout": timeout}
        )


class PermissionDeniedError(ToolError):
    """Agent lacks permission for tool."""

    def __init__(self, agent_id: str, tool_name: str, required_scope: str):
        super().__init__(
            message=f"Permission denied for {tool_name}",
            error_code="TOOL_PERMISSION_DENIED",
            details={
                "agent_id": agent_id,
                "tool": tool_name,
                "required_scope": required_scope
            }
        )


class ToolNotFoundError(ToolError):
    """Tool not found in registry."""

    def __init__(self, tool_name: str):
        super().__init__(
            message=f"Tool not found: {tool_name}",
            error_code="TOOL_NOT_FOUND",
            details={"tool": tool_name}
        )


class ToolValidationError(ToolError):
    """Tool input validation failed."""

    def __init__(self, tool_name: str, errors: list[str]):
        super().__init__(
            message=f"Tool {tool_name} validation failed",
            error_code="TOOL_VALIDATION_ERROR",
            details={"tool": tool_name, "errors": errors}
        )


# =============================================================================
# Memory Errors
# =============================================================================

class MemoryError(AIOSError):
    """Memory operation error."""
    pass


class MemoryIsolationError(MemoryError):
    """Cross-session memory access attempted."""

    def __init__(self, session_id: str, attempted_session: str):
        super().__init__(
            message="Cross-session memory access denied",
            error_code="MEMORY_ISOLATION_VIOLATION",
            details={
                "current_session": session_id,
                "attempted_session": attempted_session
            }
        )


class MissingTTLError(MemoryError):
    """TTL required for Tier 1 write."""

    def __init__(self, key: str):
        super().__init__(
            message=f"TTL required for key: {key}",
            error_code="MEMORY_MISSING_TTL",
            details={"key": key}
        )


class MemorySizeExceededError(MemoryError):
    """Memory size limit exceeded."""

    def __init__(self, key: str, size: int, limit: int):
        super().__init__(
            message=f"Memory size exceeded: {size} > {limit} bytes",
            error_code="MEMORY_SIZE_EXCEEDED",
            details={"key": key, "size": size, "limit": limit}
        )


class TierNotAvailableError(MemoryError):
    """Requested memory tier not available."""

    def __init__(self, tier: str, reason: str):
        super().__init__(
            message=f"Memory tier {tier} not available: {reason}",
            error_code="MEMORY_TIER_UNAVAILABLE",
            details={"tier": tier, "reason": reason}
        )


# =============================================================================
# Secret Errors
# =============================================================================

class SecretError(AIOSError):
    """Secret management error."""
    pass


class SecretNotFoundError(SecretError):
    """Secret not found in vault."""

    def __init__(self, secret_name: str):
        super().__init__(
            message=f"Secret not found: {secret_name}",
            error_code="SECRET_NOT_FOUND",
            details={"secret_name": secret_name}
        )


class SecretAccessDeniedError(SecretError):
    """Access denied to secret."""

    def __init__(self, secret_name: str, reason: str):
        super().__init__(
            message=f"Access denied to secret: {secret_name}",
            error_code="SECRET_ACCESS_DENIED",
            details={"secret_name": secret_name, "reason": reason}
        )


class SecretExpiredError(SecretError):
    """Secret has expired."""

    def __init__(self, secret_name: str, expired_at: str):
        super().__init__(
            message=f"Secret expired: {secret_name}",
            error_code="SECRET_EXPIRED",
            details={"secret_name": secret_name, "expired_at": expired_at}
        )


# =============================================================================
# Session Errors
# =============================================================================

class SessionError(AIOSError):
    """Session management error."""
    pass


class SessionNotFoundError(SessionError):
    """Session does not exist."""

    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session not found: {session_id}",
            error_code="SESSION_NOT_FOUND",
            details={"session_id": session_id}
        )


class SessionExpiredError(SessionError):
    """Session has expired."""

    def __init__(self, session_id: str, expired_at: str):
        super().__init__(
            message=f"Session expired: {session_id}",
            error_code="SESSION_EXPIRED",
            details={"session_id": session_id, "expired_at": expired_at}
        )


class SessionClosedError(SessionError):
    """Session has been explicitly closed."""

    def __init__(self, session_id: str, closed_at: str):
        super().__init__(
            message=f"Session closed: {session_id}",
            error_code="SESSION_CLOSED",
            details={"session_id": session_id, "closed_at": closed_at}
        )


class MaxConcurrentTasksError(SessionError):
    """Maximum concurrent tasks exceeded."""

    def __init__(self, session_id: str, current: int, limit: int):
        super().__init__(
            message=f"Max concurrent tasks exceeded: {current}/{limit}",
            error_code="SESSION_MAX_TASKS",
            details={"session_id": session_id, "current": current, "limit": limit}
        )


# =============================================================================
# Task Queue Errors
# =============================================================================

class TaskQueueError(AIOSError):
    """Task queue operation error."""
    pass


class TaskNotFoundError(TaskQueueError):
    """Task not found in queue."""

    def __init__(self, task_id: str):
        super().__init__(
            message=f"Task not found: {task_id}",
            error_code="TASK_NOT_FOUND",
            details={"task_id": task_id}
        )


class TaskAlreadyExistsError(TaskQueueError):
    """Task already exists in queue."""

    def __init__(self, task_id: str):
        super().__init__(
            message=f"Task already exists: {task_id}",
            error_code="TASK_ALREADY_EXISTS",
            details={"task_id": task_id}
        )


# =============================================================================
# Configuration Errors
# =============================================================================

class ConfigurationError(AIOSError):
    """Configuration error."""
    pass


class InvalidConfigurationError(ConfigurationError):
    """Invalid configuration value."""

    def __init__(self, key: str, value: Any, reason: str):
        super().__init__(
            message=f"Invalid configuration: {key}={value}",
            error_code="CONFIG_INVALID",
            details={"key": key, "value": value, "reason": reason}
        )


class MissingConfigurationError(ConfigurationError):
    """Required configuration missing."""

    def __init__(self, key: str):
        super().__init__(
            message=f"Missing required configuration: {key}",
            error_code="CONFIG_MISSING",
            details={"key": key}
        )

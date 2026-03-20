"""Tests for exception hierarchy."""

import pytest

from ai_os.core.exceptions import (
    AIOSError,
    HarmfulActionError,
    ApprovalRequiredError,
    CircuitBreakerOpenError,
    ModelUnavailableError,
    BudgetExceededError,
    ToolTimeoutError,
    PermissionDeniedError,
    SecretNotFoundError,
    SessionNotFoundError,
)


class TestAIOSError:
    """Tests for base exception."""

    def test_basic_exception(self):
        """Test basic exception creation."""
        exc = AIOSError("Test error", "TEST_ERROR", {"key": "value"})

        assert exc.message == "Test error"
        assert exc.error_code == "TEST_ERROR"
        assert exc.details == {"key": "value"}
        assert str(exc) == "[TEST_ERROR] Test error"

    def test_to_dict(self):
        """Test conversion to dictionary."""
        exc = AIOSError("Test", "TEST", {"foo": "bar"})
        result = exc.to_dict()

        assert result == {
            "error_code": "TEST_ERROR",
            "message": "Test",
            "details": {"foo": "bar"}
        }


class TestSafetyErrors:
    """Tests for safety-related errors."""

    def test_harmful_action_error(self):
        """Test harmful action error."""
        exc = HarmfulActionError(8, "rm -rf / detected")

        assert exc.risk_level == 8
        assert exc.error_code == "SAFETY_HARMFUL_ACTION"
        assert "rm -rf" in exc.message

    def test_approval_required_error(self):
        """Test approval required error."""
        exc = ApprovalRequiredError("approval-123", "Medium risk action")

        assert exc.approval_id == "approval-123"
        assert exc.error_code == "SAFETY_APPROVAL_REQUIRED"

    def test_circuit_breaker_open_error(self):
        """Test circuit breaker error."""
        exc = CircuitBreakerOpenError("test_service")

        assert exc.error_code == "SAFETY_CIRCUIT_OPEN"
        assert "test_service" in exc.message


class TestModelErrors:
    """Tests for model-related errors."""

    def test_model_unavailable_error(self):
        """Test model unavailable error."""
        exc = ModelUnavailableError("claude-3", "API timeout")

        assert exc.error_code == "MODEL_UNAVAILABLE"
        assert "claude-3" in exc.message

    def test_budget_exceeded_error(self):
        """Test budget exceeded error."""
        exc = BudgetExceededError("session-123", 10.50, 10.00)

        assert exc.error_code == "MODEL_BUDGET_EXCEEDED"
        assert "$10.50" in exc.message


class TestToolErrors:
    """Tests for tool-related errors."""

    def test_tool_timeout_error(self):
        """Test tool timeout error."""
        exc = ToolTimeoutError("bash", 30.0)

        assert exc.error_code == "TOOL_TIMEOUT"
        assert "bash" in exc.message
        assert "30s" in exc.message

    def test_permission_denied_error(self):
        """Test permission denied error."""
        exc = PermissionDeniedError("agent-1", "bash", "shell")

        assert exc.error_code == "TOOL_PERMISSION_DENIED"
        assert "agent-1" in str(exc.details)


class TestSecretErrors:
    """Tests for secret-related errors."""

    def test_secret_not_found_error(self):
        """Test secret not found error."""
        exc = SecretNotFoundError("api_key")

        assert exc.error_code == "SECRET_NOT_FOUND"
        assert "api_key" in exc.message


class TestSessionErrors:
    """Tests for session-related errors."""

    def test_session_not_found_error(self):
        """Test session not found error."""
        exc = SessionNotFoundError("session-123")

        assert exc.error_code == "SESSION_NOT_FOUND"
        assert "session-123" in exc.message

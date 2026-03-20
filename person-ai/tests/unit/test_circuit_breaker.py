"""Tests for circuit breaker pattern."""

import pytest
import time

from ai_os.safety.circuit_breaker import CircuitBreaker, CircuitState
from ai_os.core.exceptions import CircuitBreakerOpenError


class TestCircuitBreaker:
    """Tests for circuit breaker."""

    def test_initial_state(self):
        """Test initial state is closed."""
        cb = CircuitBreaker()

        assert cb.state == CircuitState.CLOSED
        assert cb.can_execute() is True

    def test_record_success(self):
        """Test recording success."""
        cb = CircuitBreaker()
        cb.record_success()

        assert cb.failures == 0

    def test_record_failure_opens_circuit(self):
        """Test failures open circuit."""
        cb = CircuitBreaker(failure_threshold=3)

        cb.record_failure()
        cb.record_failure()
        assert cb.state == CircuitState.CLOSED

        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.can_execute() is False

    def test_recovery_timeout(self):
        """Test recovery after timeout."""
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1)

        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.can_execute() is False

        # Wait for recovery
        time.sleep(0.15)
        assert cb.can_execute() is True
        assert cb.state == CircuitState.HALF_OPEN

    def test_half_open_success_closes(self):
        """Test success in half-open closes circuit."""
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1)

        cb.record_failure()
        time.sleep(0.15)

        # Should be half-open
        assert cb.state == CircuitState.HALF_OPEN

        cb.record_success()
        assert cb.state == CircuitState.CLOSED

    def test_half_open_failure_reopens(self):
        """Test failure in half-open reopens circuit."""
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1)

        cb.record_failure()
        time.sleep(0.15)

        assert cb.state == CircuitState.HALF_OPEN

        cb.record_failure()
        assert cb.state == CircuitState.OPEN

    def test_half_open_max_calls(self):
        """Test max calls in half-open state."""
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1, half_open_max_calls=2)

        cb.record_failure()
        time.sleep(0.15)

        # Use up half-open calls
        assert cb.can_execute() is True  # First call
        assert cb.can_execute() is True  # Second call
        assert cb.can_execute() is False  # Third call blocked

    def test_get_stats(self):
        """Test getting stats."""
        cb = CircuitBreaker(failure_threshold=5)

        stats = cb.get_stats()
        assert stats["state"] == "closed"
        assert stats["failures"] == 0
        assert stats["failure_threshold"] == 5

        cb.record_failure()
        stats = cb.get_stats()
        assert stats["failures"] == 1


class TestCircuitBreakerMixin:
    """Tests for circuit breaker mixin."""

    @pytest.mark.asyncio
    async def test_execute_with_circuit_breaker_success(self):
        """Test successful execution with circuit breaker."""
        from ai_os.safety.circuit_breaker import CircuitBreakerMixin

        class TestClass(CircuitBreakerMixin):
            async def operation(self):
                return "success"

        obj = TestClass()
        result = await obj.execute_with_circuit_breaker(obj.operation)

        assert result == "success"

    @pytest.mark.asyncio
    async def test_execute_with_circuit_breaker_failure(self):
        """Test failed execution with circuit breaker."""
        from ai_os.safety.circuit_breaker import CircuitBreakerMixin

        class TestClass(CircuitBreakerMixin):
            async def operation(self):
                raise ValueError("test error")

        obj = TestClass()

        with pytest.raises(ValueError):
            await obj.execute_with_circuit_breaker(obj.operation)

        assert obj.circuit_breaker.failures == 1

    @pytest.mark.asyncio
    async def test_execute_with_open_circuit(self):
        """Test execution with open circuit."""
        from ai_os.safety.circuit_breaker import CircuitBreakerMixin

        class TestClass(CircuitBreakerMixin):
            async def operation(self):
                return "success"

        obj = TestClass()
        obj.circuit_breaker.state = CircuitState.OPEN

        with pytest.raises(CircuitBreakerOpenError):
            await obj.execute_with_circuit_breaker(obj.operation)

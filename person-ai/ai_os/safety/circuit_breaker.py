"""Circuit breaker pattern for safety classifier.

Implements the circuit breaker pattern to prevent cascading failures
when the safety classifier is experiencing issues.
"""

import time
from enum import Enum
from dataclasses import dataclass, field
from typing import Callable, Optional

import structlog

from ai_os.observability.metrics import CIRCUIT_BREAKER_STATE

logger = structlog.get_logger()


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject fast
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class CircuitBreaker:
    """Circuit breaker pattern for safety classifier.

    The circuit breaker starts in CLOSED state (normal operation).
    After `failure_threshold` failures, it transitions to OPEN state
    and rejects requests immediately. After `recovery_timeout` seconds,
    it transitions to HALF_OPEN and allows a limited number of test requests.
    If these succeed, it returns to CLOSED; otherwise, it goes back to OPEN.

    Attributes:
        failure_threshold: Number of failures before opening circuit
        recovery_timeout: Seconds to wait before attempting recovery
        half_open_max_calls: Max calls to allow in half-open state
    """

    failure_threshold: int = 5
    recovery_timeout: int = 30  # seconds
    half_open_max_calls: int = 3

    state: CircuitState = field(default=CircuitState.CLOSED, init=False)
    failures: int = field(default=0, init=False)
    last_failure_time: Optional[float] = field(default=None, init=False)
    half_open_calls: int = field(default=0, init=False)

    def __post_init__(self):
        """Initialize metrics."""
        self._update_metric()

    def _update_metric(self) -> None:
        """Update Prometheus metric with current state."""
        state_value = {
            CircuitState.CLOSED: 0,
            CircuitState.OPEN: 1,
            CircuitState.HALF_OPEN: 2
        }.get(self.state, 0)
        CIRCUIT_BREAKER_STATE.labels(service="harm_classifier").set(state_value)

    def can_execute(self) -> bool:
        """Check if execution is allowed.

        Returns:
            True if execution should proceed, False if circuit is open
        """
        if self.state == CircuitState.CLOSED:
            return True

        elif self.state == CircuitState.OPEN:
            # Check if recovery timeout has elapsed
            if self.last_failure_time and time.time() - self.last_failure_time > self.recovery_timeout:
                logger.info("Circuit breaker entering half-open state")
                self.state = CircuitState.HALF_OPEN
                self.half_open_calls = 0
                self._update_metric()
                return True
            return False

        elif self.state == CircuitState.HALF_OPEN:
            if self.half_open_calls < self.half_open_max_calls:
                self.half_open_calls += 1
                return True
            return False

        return False

    def record_success(self) -> None:
        """Record a successful execution."""
        self.failures = 0

        if self.state == CircuitState.HALF_OPEN:
            logger.info("Circuit breaker closing - recovery successful")
            self.state = CircuitState.CLOSED
            self.half_open_calls = 0
            self._update_metric()

    def record_failure(self) -> None:
        """Record a failed execution."""
        self.failures += 1
        self.last_failure_time = time.time()

        if self.failures >= self.failure_threshold:
            if self.state != CircuitState.OPEN:
                logger.warning(
                    "Circuit breaker opening",
                    failures=self.failures,
                    threshold=self.failure_threshold
                )
                self.state = CircuitState.OPEN
                self._update_metric()

    def get_state(self) -> CircuitState:
        """Get current circuit state."""
        return self.state

    def get_stats(self) -> dict:
        """Get circuit breaker statistics."""
        return {
            "state": self.state.value,
            "failures": self.failures,
            "failure_threshold": self.failure_threshold,
            "last_failure_time": self.last_failure_time,
            "half_open_calls": self.half_open_calls,
            "recovery_timeout": self.recovery_timeout
        }


class CircuitBreakerMixin:
    """Mixin to add circuit breaker functionality to a class."""

    def __init__(self, circuit_breaker: Optional[CircuitBreaker] = None):
        """Initialize with optional circuit breaker."""
        self.circuit_breaker = circuit_breaker or CircuitBreaker()

    async def execute_with_circuit_breaker(
        self,
        operation: Callable,
        *args,
        **kwargs
    ):
        """Execute an operation with circuit breaker protection.

        Args:
            operation: The async operation to execute
            *args: Positional arguments for the operation
            **kwargs: Keyword arguments for the operation

        Returns:
            The result of the operation

        Raises:
            CircuitBreakerOpenError: If circuit breaker is open
        """
        from ai_os.core.exceptions import CircuitBreakerOpenError

        if not self.circuit_breaker.can_execute():
            raise CircuitBreakerOpenError("harm_classifier")

        try:
            result = await operation(*args, **kwargs)
            self.circuit_breaker.record_success()
            return result
        except Exception as e:
            self.circuit_breaker.record_failure()
            raise

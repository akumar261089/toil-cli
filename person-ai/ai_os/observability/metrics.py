"""Prometheus metrics for AI OS observability.

Provides counters, histograms, and gauges for monitoring system health and performance.
"""

import asyncio
import functools
import time
from typing import Any, Callable, TypeVar

from prometheus_client import Counter, Gauge, Histogram, Info, generate_latest, CONTENT_TYPE_LATEST

# Type variable for generic function
F = TypeVar("F", bound=Callable[..., Any])

# =============================================================================
# Request Metrics
# =============================================================================

REQUEST_COUNT = Counter(
    'aios_requests_total',
    'Total requests',
    ['method', 'endpoint', 'status_code']
)

REQUEST_DURATION = Histogram(
    'aios_request_duration_seconds',
    'Request duration',
    ['method', 'endpoint'],
    buckets=[.005, .01, .025, .05, .075, .1, .25, .5, .75, 1.0, 2.5, 5.0, 7.5, 10.0]
)

# =============================================================================
# Model Metrics
# =============================================================================

MODEL_REQUESTS = Counter(
    'aios_model_requests_total',
    'Model API requests',
    ['model', 'task_type', 'status']
)

MODEL_COST = Counter(
    'aios_model_cost_usd',
    'Model API cost in USD',
    ['model', 'task_type']
)

MODEL_TOKENS = Counter(
    'aios_model_tokens_total',
    'Tokens used',
    ['model', 'token_type']  # input, output
)

MODEL_LATENCY = Histogram(
    'aios_model_latency_seconds',
    'Model API latency',
    ['model', 'task_type'],
    buckets=[.1, .25, .5, 1, 2.5, 5, 10, 30, 60]
)

# =============================================================================
# Tool Metrics
# =============================================================================

TOOL_EXECUTIONS = Counter(
    'aios_tool_executions_total',
    'Tool executions',
    ['tool_name', 'status', 'verdict']  # status: success, error, timeout
)

TOOL_DURATION = Histogram(
    'aios_tool_duration_seconds',
    'Tool execution duration',
    ['tool_name'],
    buckets=[.001, .005, .01, .025, .05, .1, .25, .5, 1, 2.5, 5, 10, 30]
)

# =============================================================================
# Memory Metrics
# =============================================================================

MEMORY_OPERATIONS = Counter(
    'aios_memory_operations_total',
    'Memory operations',
    ['tier', 'operation', 'result']  # tier: working, session
)

MEMORY_LATENCY = Histogram(
    'aios_memory_latency_seconds',
    'Memory operation latency',
    ['tier', 'operation'],
    buckets=[.001, .005, .01, .025, .05, .1, .25]
)

MEMORY_SIZE = Gauge(
    'aios_memory_size_bytes',
    'Memory size by session',
    ['tier', 'session_id']
)

# =============================================================================
# Safety Metrics
# =============================================================================

SAFETY_CHECKS = Counter(
    'aios_safety_checks_total',
    'Safety checks performed',
    ['verdict', 'risk_level_bucket']  # verdict: allow, block, pending
)

SAFETY_LATENCY = Histogram(
    'aios_safety_latency_seconds',
    'Safety check latency',
    buckets=[.001, .005, .01, .025, .05, .1]
)

CIRCUIT_BREAKER_STATE = Gauge(
    'aios_circuit_breaker_state',
    'Circuit breaker state (0=closed, 1=open, 2=half_open)',
    ['service']
)

# =============================================================================
# Session Metrics
# =============================================================================

ACTIVE_SESSIONS = Gauge(
    'aios_active_sessions',
    'Number of active sessions'
)

SESSION_COST = Gauge(
    'aios_session_cost_usd',
    'Current session cost',
    ['session_id']
)

SESSION_DURATION = Histogram(
    'aios_session_duration_seconds',
    'Session duration',
    buckets=[60, 300, 600, 1800, 3600, 7200, 14400]  # 1min to 4 hours
)

# =============================================================================
# Task Queue Metrics
# =============================================================================

TASK_QUEUE_SIZE = Gauge(
    'aios_task_queue_size',
    'Number of tasks in queue'
)

TASK_PROCESSING_DURATION = Histogram(
    'aios_task_processing_duration_seconds',
    'Task processing duration',
    ['status'],  # completed, failed
    buckets=[.1, .5, 1, 2.5, 5, 10, 30, 60, 300]
)

# =============================================================================
# System Metrics
# =============================================================================

SYSTEM_INFO = Info('aios_build', 'Build information')

# =============================================================================
# Decorators
# =============================================================================

def timed(metric: Histogram, labels: dict[str, str] | None = None) -> Callable[[F], F]:
    """Decorator to time function execution and record to histogram.

    Args:
        metric: The histogram metric to record to
        labels: Optional labels to apply

    Returns:
        Decorated function
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                result = await func(*args, **kwargs)
                if labels:
                    metric.labels(**labels).observe(time.time() - start)
                else:
                    metric.observe(time.time() - start)
                return result
            except Exception:
                raise

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                result = func(*args, **kwargs)
                if labels:
                    metric.labels(**labels).observe(time.time() - start)
                else:
                    metric.observe(time.time() - start)
                return result
            except Exception:
                raise

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper  # type: ignore
    return decorator


def counted(metric: Counter, labels: dict[str, str] | None = None) -> Callable[[F], F]:
    """Decorator to count function invocations.

    Args:
        metric: The counter metric to increment
        labels: Optional labels to apply

    Returns:
        Decorated function
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            if labels:
                metric.labels(**labels).inc()
            else:
                metric.inc()
            return await func(*args, **kwargs)

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            if labels:
                metric.labels(**labels).inc()
            else:
                metric.inc()
            return func(*args, **kwargs)

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper  # type: ignore
    return decorator


def get_metrics() -> tuple[bytes, str]:
    """Get current metrics in Prometheus format.

    Returns:
        Tuple of (metrics_bytes, content_type)
    """
    return generate_latest(), CONTENT_TYPE_LATEST

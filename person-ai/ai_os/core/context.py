"""Async context propagation using contextvars.

This module provides request-scoped context that propagates through the async
call stack without explicit parameter passing.
"""

import contextvars
from dataclasses import dataclass, field
from typing import Any, Optional
import uuid

# Context variables (thread-safe for async)
request_context: contextvars.ContextVar[Optional["RequestContext"]] = contextvars.ContextVar(
    'request_context',
    default=None
)


@dataclass(frozen=True)
class RequestContext:
    """Immutable request-scoped context.

    This context is automatically propagated through async calls using
    contextvars, eliminating the need to pass request data explicitly
    through every function call.

    Attributes:
        user_id: The authenticated user ID
        session_id: The current session ID
        correlation_id: Cross-service correlation ID for tracing
        request_id: Unique ID for this specific request
        client_ip: Optional client IP address
        metadata: Additional request metadata
    """
    user_id: str
    session_id: str
    correlation_id: str
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    client_ip: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert context to dictionary for logging/serialization."""
        return {
            "user_id": self.user_id,
            "session_id": self.session_id,
            "correlation_id": self.correlation_id,
            "request_id": self.request_id,
            "client_ip": self.client_ip,
            **self.metadata
        }

    def with_metadata(self, **kwargs: Any) -> "RequestContext":
        """Create a new context with additional metadata."""
        new_metadata = {**self.metadata, **kwargs}
        return RequestContext(
            user_id=self.user_id,
            session_id=self.session_id,
            correlation_id=self.correlation_id,
            request_id=self.request_id,
            client_ip=self.client_ip,
            metadata=new_metadata
        )


def get_current_context() -> RequestContext | None:
    """Get the current request context.

    Returns:
        The current RequestContext or None if not in a request scope.
    """
    return request_context.get()


def set_current_context(ctx: RequestContext) -> contextvars.Token:
    """Set the current request context.

    Args:
        ctx: The RequestContext to set

    Returns:
        A token that can be used to reset the context.
    """
    return request_context.set(ctx)


def reset_context(token: contextvars.Token) -> None:
    """Reset the context to its previous value.

    Args:
        token: The token returned by set_current_context
    """
    request_context.reset(token)


def clear_context() -> None:
    """Clear the current context."""
    request_context.set(None)


class ContextManager:
    """Context manager for request-scoped context.

    Usage:
        async with ContextManager(user_id="123", session_id="abc"):
            # Context is available here
            ctx = get_current_context()
            await some_function()  # Context propagates automatically
        # Context is cleared here
    """

    def __init__(
        self,
        user_id: str,
        session_id: str,
        correlation_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        **metadata: Any
    ):
        self.ctx = RequestContext(
            user_id=user_id,
            session_id=session_id,
            correlation_id=correlation_id or str(uuid.uuid4()),
            client_ip=client_ip,
            metadata=metadata
        )
        self.token: Optional[contextvars.Token] = None

    async def __aenter__(self) -> RequestContext:
        """Enter the context scope."""
        self.token = set_current_context(self.ctx)
        return self.ctx

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit the context scope."""
        if self.token:
            reset_context(self.token)

    def __enter__(self) -> RequestContext:
        """Synchronous entry (for use in sync code)."""
        self.token = set_current_context(self.ctx)
        return self.ctx

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Synchronous exit."""
        if self.token:
            reset_context(self.token)


def require_context() -> RequestContext:
    """Get the current context, raising an error if not set.

    Returns:
        The current RequestContext

    Raises:
        RuntimeError: If no context is set
    """
    ctx = get_current_context()
    if ctx is None:
        raise RuntimeError("RequestContext not set. Use ContextManager or middleware.")
    return ctx

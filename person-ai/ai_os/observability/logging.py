"""Structured logging configuration using structlog.

Provides JSON-formatted logging with request context injection.
"""

import logging
import sys
from typing import Any

import structlog

from ai_os.core.context import get_current_context


def add_context_to_log(logger: Any, method_name: str, event_dict: dict) -> dict:
    """Processor to inject request context into all log entries."""
    ctx = get_current_context()
    if ctx:
        event_dict["user_id"] = ctx.user_id
        event_dict["session_id"] = ctx.session_id
        event_dict["correlation_id"] = ctx.correlation_id
        event_dict["request_id"] = ctx.request_id
    return event_dict


def sanitize_secrets(logger: Any, method_name: str, event_dict: dict) -> dict:
    """Processor to redact potential secrets from log entries."""
    secret_patterns = [
        "api_key",
        "apikey",
        "api-key",
        "secret",
        "password",
        "token",
        "auth",
        "credential",
        "private_key",
    ]

    def redact_sensitive(value: Any) -> Any:
        if isinstance(value, str):
            # Check if the string looks like a secret
            lower_val = value.lower()
            for pattern in secret_patterns:
                if pattern in lower_val and len(value) > 8:
                    return "***REDACTED***"
        elif isinstance(value, dict):
            return {
                k: "***REDACTED***" if any(p in k.lower() for p in secret_patterns) else redact_sensitive(v)
                for k, v in value.items()
            }
        elif isinstance(value, list):
            return [redact_sensitive(item) for item in value]
        return value

    # Redact sensitive fields in event_dict
    for key in list(event_dict.keys()):
        if any(pattern in key.lower() for pattern in secret_patterns):
            event_dict[key] = "***REDACTED***"
        else:
            event_dict[key] = redact_sensitive(event_dict[key])

    return event_dict


def configure_logging(log_level: str = "INFO", json_format: bool = True) -> None:
    """Configure structured logging for the application.

    Args:
        log_level: The logging level (DEBUG, INFO, WARNING, ERROR)
        json_format: Whether to use JSON format (production) or console (development)
    """
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_context_to_log,
        sanitize_secrets,
    ]

    if json_format:
        # Production: JSON format
        structlog.configure(
            processors=shared_processors + [
                structlog.processors.dict_tracebacks,
                structlog.processors.JSONRenderer()
            ],
            wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, log_level)),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        # Development: Console format with colors
        structlog.configure(
            processors=shared_processors + [
                structlog.dev.ConsoleRenderer(colors=True)
            ],
            wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, log_level)),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )

    # Configure standard library logging to use structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level),
    )

    # Redirect standard library loggers through structlog
    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, log_level)),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: Optional logger name

    Returns:
        A configured structlog logger
    """
    return structlog.get_logger(name)

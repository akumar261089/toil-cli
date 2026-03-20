"""API lifespan management for startup and shutdown.

Handles initialization and validation of backends during application startup,
and cleanup during shutdown.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI

from ai_os.config import settings
from ai_os.memory.router import validate_memory_backends, close_memory_connections
from ai_os.secrets.router import validate_secrets_backend

logger = structlog.get_logger()


async def validate_backends() -> dict:
    """Validate all configured backends are available.

    Performs startup validation of:
    - Memory backends (Redis or File)
    - Secrets backends (Vault or Environment)

    Returns:
        Dict with validation results for all backends

    Raises:
        ConnectionError: If a required backend is not available
        ValueError: If configuration is invalid
    """
    results = {
        "configuration": settings.get_backend_summary(),
        "memory": {},
        "secrets": {},
    }

    logger.info(
        "Validating backends",
        memory_backend=settings.memory_backend.value,
        secrets_backend=settings.secrets_backend.value
    )

    # Validate memory backends
    try:
        memory_results = await validate_memory_backends()
        results["memory"] = memory_results
        logger.info(
            "Memory backends validated",
            tier1=memory_results["tier1"]["status"],
            tier2=memory_results["tier2"]["status"]
        )
    except ConnectionError as e:
        logger.error("Memory backend validation failed", error=str(e))
        raise

    # Validate secrets backend
    try:
        secrets_result = await validate_secrets_backend()
        results["secrets"] = secrets_result
        logger.info("Secrets backend validated", status=secrets_result["status"])
    except ConnectionError as e:
        logger.error("Secrets backend validation failed", error=str(e))
        raise

    # Ensure data directories exist
    settings.ensure_directories()
    logger.info(
        "Data directories ensured",
        data_dir=str(settings.data_dir)
    )

    return results


def log_startup_summary(validation_results: dict) -> None:
    """Log a summary of the startup configuration.

    Args:
        validation_results: Results from validate_backends()
    """
    config = validation_results["configuration"]

    logger.info("=" * 60)
    logger.info("AI OS Startup Summary")
    logger.info("=" * 60)
    logger.info(f"Environment: {config['app_mode']}")
    logger.info(f"Memory Backend: {config['memory_backend']}")
    logger.info(f"Secrets Backend: {config['secrets_backend']}")
    logger.info(f"Data Directory: {config['data_dir']}")

    if config.get('redis_url'):
        # Mask credentials in URL
        url = config['redis_url']
        if '@' in url:
            url = url.replace(url.split('@')[0].split('://')[-1], '***')
        logger.info(f"Redis URL: {url}")

    if config.get('vault_addr'):
        logger.info(f"Vault Address: {config['vault_addr']}")

    logger.info("-" * 60)
    logger.info("Backend Status:")

    memory = validation_results.get("memory", {})
    tier1 = memory.get("tier1", {})
    tier2 = memory.get("tier2", {})
    logger.info(f"  Tier 1 Memory: {tier1.get('status', 'unknown')} ({tier1.get('backend', 'unknown')})")
    logger.info(f"  Tier 2 Memory: {tier2.get('status', 'unknown')} ({tier2.get('backend', 'unknown')})")

    secrets = validation_results.get("secrets", {})
    logger.info(f"  Secrets: {secrets.get('status', 'unknown')} ({secrets.get('backend', 'unknown')})")

    logger.info("=" * 60)


async def shutdown_backends() -> None:
    """Shutdown all backends gracefully.

    Closes connections and performs cleanup.
    """
    logger.info("Shutting down backends...")

    # Close memory connections
    await close_memory_connections()

    logger.info("Backends shutdown complete")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager for backend validation.

    Usage:
        app = FastAPI(lifespan=lifespan)

    Or integrate into existing lifespan:
        @asynccontextmanager
        async def custom_lifespan(app: FastAPI):
            # Run backend validation
            results = await validate_backends()
            log_startup_summary(results)
            yield
            await shutdown_backends()
    """
    # Startup
    try:
        validation_results = await validate_backends()
        log_startup_summary(validation_results)
    except Exception as e:
        logger.error("Startup validation failed", error=str(e))
        raise RuntimeError(f"Failed to start AI OS: {e}") from e

    yield

    # Shutdown
    await shutdown_backends()


# Convenience function for integrating into existing lifespan
async def startup_validation() -> dict:
    """Run startup validation and return results.

    Use this when integrating into an existing lifespan manager.

    Returns:
        Validation results dict

    Example:
        @asynccontextmanager
        async def existing_lifespan(app: FastAPI):
            # Validate backends
            results = await startup_validation()
            # ... other startup code ...
            yield
            # ... other shutdown code ...
            await shutdown_backends()
    """
    validation_results = await validate_backends()
    log_startup_summary(validation_results)
    return validation_results

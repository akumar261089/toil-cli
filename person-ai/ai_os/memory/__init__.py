"""Memory module.

Provides multi-tier memory storage with support for:
- Redis backend (production): Fast, distributed, with TTL support
- File backend (local dev): JSON file-based storage, no external dependencies
"""

from ai_os.memory.working import Tier1Memory
from ai_os.memory.session import Tier2Memory
from ai_os.memory.stack import MemoryStack, MemoryTier
from ai_os.memory.file_backend import FileMemoryBackend
from ai_os.memory.client import MemoryClient
from ai_os.memory.router import (
    get_tier1_memory,
    get_tier2_memory,
    create_tier1_memory,
    create_tier2_memory,
    close_memory_connections,
    validate_memory_backends,
    reset_memory_clients,
)

__all__ = [
    # Legacy classes
    "Tier1Memory",
    "Tier2Memory",
    "MemoryStack",
    "MemoryTier",
    # New file-based backend
    "FileMemoryBackend",
    # Abstract client
    "MemoryClient",
    # Router functions
    "get_tier1_memory",
    "get_tier2_memory",
    "create_tier1_memory",
    "create_tier2_memory",
    "close_memory_connections",
    "validate_memory_backends",
    "reset_memory_clients",
]

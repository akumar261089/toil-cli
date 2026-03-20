"""AI OS Configuration module.

Provides centralized configuration management with support for
multiple backends (Redis/Local for memory, Vault/Env for secrets).
"""

from ai_os.config.backends import MemoryBackend, SecretsBackend, AppEnvironment
from ai_os.config.settings import Settings, settings

__all__ = [
    "MemoryBackend",
    "SecretsBackend",
    "AppEnvironment",
    "Settings",
    "settings",
]

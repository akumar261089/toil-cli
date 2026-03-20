from dataclasses import dataclass
from typing import Literal

@dataclass
class SandboxConfig:
    image: str = "ai_os_sandbox:latest"
    network: Literal["none", "restricted", "full"] = "none"
    cpu_limit: float = 2.0  # cores
    mem_limit_mb: int = 2048  # MB
    disk_limit_gb: int = 5  # GB
    lifetime_seconds: int = 7200  # 2h max
    session_id: str = ""
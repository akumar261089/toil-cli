import docker
from docker.models.containers import Container
from docker.errors import APIError
from .config import SandboxConfig
from typing import Optional
import asyncio
import logging
import time

logger = logging.getLogger(__name__)


class SandboxManager:
    def __init__(self):
        self.docker_client = docker.from_env()
        self._sandboxes: dict[str, Container] = {}

    async def create(self, config: SandboxConfig) -> str:
        """Create a new sandbox container and return session_id."""
        try:
            container = self.docker_client.containers.run(
                image=config.image,
                command="sleep infinity",  # kept alive; exec commands via docker exec
                detach=True,
                network_mode=config.network,
                mem_limit=f"{config.mem_limit_mb}m",
                nano_cpus=int(config.cpu_limit * 1e9),
                read_only=False,
                user="1000:1000",  # non-root sandbox user
                security_opt=[
                    "no-new-privileges:true",
                    f"seccomp={self._get_seccomp_path()}"
                ],
                cap_drop=["ALL"],  # drop all Linux capabilities
                cap_add=["CHOWN", "DAC_OVERRIDE", "SETUID", "SETGID"],  # minimal required
                volumes={
                    f"workspace-{config.session_id}": {
                        "bind": "/workspace",
                        "mode": "rw"
                    }
                },
                tmpfs={"/tmp": "size=512m"},  # ephemeral /tmp
                environment={},
                labels={
                    "ai_os.session_id": config.session_id,
                    "ai_os.created_at": str(asyncio.get_event_loop().time())
                }
            )
            
            self._sandboxes[config.session_id] = container
            logger.info(f"Created sandbox container {container.id} for session {config.session_id}")
            return config.session_id
            
        except Exception as e:
            logger.error(f"Failed to create sandbox: {e}")
            raise

    async def exec(self, session_id: str, command: str, timeout: int = 30) -> dict:
        """Execute a command in the sandbox and return result with separate stdout/stderr."""
        if session_id not in self._sandboxes:
            raise ValueError(f"No sandbox found for session {session_id}")
            
        container = self._sandboxes[session_id]
        
        try:
            start_time = time.time()
            
            # Execute command in container with demux=True to separate stdout/stderr
            exec_result = container.exec_run(
                command,
                stdout=True,
                stderr=True,
                demux=True,  # This separates stdout and stderr
                stream=False,
                timeout=timeout
            )
            
            end_time = time.time()
            duration_ms = int((end_time - start_time) * 1000)
            
            stdout_data, stderr_data = exec_result.output
            
            return {
                "stdout": stdout_data.decode('utf-8', errors='replace') if stdout_data else "",
                "stderr": stderr_data.decode('utf-8', errors='replace') if stderr_data else "",
                "exit_code": exec_result.exit_code,
                "duration_ms": duration_ms,
                "timed_out": False
            }
        except APIError as e:
            if "timeout" in str(e).lower() or "deadline exceeded" in str(e).lower():
                end_time = time.time()
                duration_ms = int((end_time - start_time) * 1000)
                logger.warning(f"Command timed out after {timeout}s: {command}")
                return {
                    "stdout": "",
                    "stderr": f"Command timed out after {timeout}s",
                    "exit_code": -1,  # Indicate timeout
                    "duration_ms": duration_ms,
                    "timed_out": True
                }
            else:
                logger.error(f"Docker API error during exec: {e}")
                raise
        except Exception as e:
            logger.error(f"Failed to exec command in sandbox: {e}")
            raise

    async def destroy(self, session_id: str) -> bool:
        """Stop and remove the sandbox container."""
        if session_id not in self._sandboxes:
            logger.warning(f"No sandbox found for session {session_id}")
            return False
            
        container = self._sandboxes[session_id]
        
        try:
            container.stop(timeout=10)
            container.remove()
            del self._sandboxes[session_id]
            logger.info(f"Destroyed sandbox container {container.id} for session {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to destroy sandbox: {e}")
            return False

    def _get_seccomp_path(self) -> str:
        """Get path to seccomp profile."""
        import os
        return os.path.join(os.path.dirname(__file__), "docker", "sandbox", "seccomp.json")


# Global instance
sandbox_manager = SandboxManager()

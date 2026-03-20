import docker
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class SessionWorkspace:
    def __init__(self, docker_client: docker.DockerClient):
        self.docker_client = docker_client

    async def create(self, session_id: str) -> bool:
        """Create a named Docker volume for the session."""
        try:
            volume_name = f"workspace-{session_id}"
            # Check if volume already exists
            try:
                self.docker_client.volumes.get(volume_name)
                logger.info(f"Volume {volume_name} already exists")
                return True
            except docker.errors.NotFound:
                # Volume doesn't exist, create it
                volume = self.docker_client.volumes.create(
                    name=volume_name,
                    driver="local"
                )
                logger.info(f"Created volume {volume_name} for session {session_id}")
                return True
        except Exception as e:
            logger.error(f"Failed to create workspace volume: {e}")
            return False

    async def destroy(self, session_id: str) -> bool:
        """Remove the named Docker volume for the session."""
        try:
            volume_name = f"workspace-{session_id}"
            volume = self.docker_client.volumes.get(volume_name)
            volume.remove(force=True)
            logger.info(f"Removed volume {volume_name} for session {session_id}")
            return True
        except docker.errors.NotFound:
            logger.warning(f"Volume workspace-{session_id} not found")
            return True  # Already gone, consider it success
        except Exception as e:
            logger.error(f"Failed to destroy workspace volume: {e}")
            return False

    async def exists(self, session_id: str) -> bool:
        """Check if the workspace volume exists."""
        try:
            volume_name = f"workspace-{session_id}"
            self.docker_client.volumes.get(volume_name)
            return True
        except docker.errors.NotFound:
            return False
        except Exception as e:
            logger.error(f"Error checking workspace volume existence: {e}")
            return False


# Global instance (will be initialized with docker client)
session_workspace: Optional[SessionWorkspace] = None

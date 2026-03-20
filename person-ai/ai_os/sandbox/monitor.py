import asyncio
import logging
from typing import Optional
import docker
from docker.models.containers import Container

logger = logging.getLogger(__name__)


class SandboxResourceMonitor:
    def __init__(self, sandbox_manager):
        self.sandbox_manager = sandbox_manager
        self._monitor_tasks: dict[str, asyncio.Task] = {}
        self._alert_callbacks = []  # list of callbacks to call on alert

    def add_alert_callback(self, callback):
        """Add a callback to be called when an alert is triggered."""
        self._alert_callbacks.append(callback)

    async def start_monitoring(self, session_id: str):
        """Start monitoring resources for a sandbox session."""
        if session_id in self._monitor_tasks:
            logger.warning(f"Monitoring already started for session {session_id}")
            return

        task = asyncio.create_task(self._monitor_loop(session_id))
        self._monitor_tasks[session_id] = task
        logger.info(f"Started resource monitoring for session {session_id}")

    async def stop_monitoring(self, session_id: str):
        """Stop monitoring resources for a sandbox session."""
        if session_id not in self._monitor_tasks:
            logger.warning(f"No monitoring task found for session {session_id}")
            return

        task = self._monitor_tasks.pop(session_id)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        logger.info(f"Stopped resource monitoring for session {session_id}")

    async def _monitor_loop(self, session_id: str):
        """Main monitoring loop for a sandbox session."""
        try:
            # Get the container from sandbox_manager
            container = self.sandbox_manager._sandboxes.get(session_id)
            if not container:
                logger.error(f"No container found for session {session_id}")
                return

            while True:
                try:
                    stats = container.stats(stream=False)
                    await self._check_resources(session_id, stats)
                    await asyncio.sleep(5)  # poll every 5 seconds
                except Exception as e:
                    logger.error(f"Error getting stats for session {session_id}: {e}")
                    await asyncio.sleep(5)  # wait before retrying
        except asyncio.CancelledError:
            logger.info(f"Monitoring loop cancelled for session {session_id}")
            raise
        except Exception as e:
            logger.error(f"Monitoring loop failed for session {session_id}: {e}")

    async def _check_resources(self, session_id: str, stats: dict):
        """Check resource usage against limits and trigger alerts if needed."""
        # Extract resource usage from stats
        cpu_percent = self._calculate_cpu_percent(stats)
        mem_usage_mb = stats.get("memory_stats", {}).get("usage", 0) / (1024 * 1024)  # convert to MB
        # Disk write is not directly available in stats, we might need to parse blkio_stats
        # For simplicity, we'll skip disk write for now or set to 0
        disk_write_mb = 0  # TODO: calculate from blkio_stats if needed

        # Get sandbox config for limits (we don't have direct access, so we need to store it)
        # For now, we'll use default limits. In a real implementation, we'd store the config per session.
        cpu_limit = 2.0  # cores
        mem_limit_mb = 2048  # MB
        disk_limit_gb = 5  # GB

        # Check CPU
        if cpu_percent > (cpu_limit * 100):  # cpu_limit is in cores, cpu_percent is percentage
            await self._trigger_alert(session_id, "CPU_LIMIT_EXCEEDED", {
                "cpu_percent": cpu_percent,
                "limit": cpu_limit * 100
            })

        # Check memory
        if mem_usage_mb > mem_limit_mb:
            await self._trigger_alert(session_id, "MEMORY_LIMIT_EXCEEDED", {
                "mem_usage_mb": mem_usage_mb,
                "limit_mb": mem_limit_mb
            })
            # Optionally, we can kill the container here
            # await self.sandbox_manager.destroy(session_id)

        # Check disk write (if we had the value)
        # if disk_write_mb > (disk_limit_gb * 1024):
        #     await self._trigger_alert(session_id, "DISK_WRITE_LIMIT_EXCEEDED", {...})

    def _calculate_cpu_percent(self, stats: dict) -> float:
        """Calculate CPU percentage from stats."""
        cpu_delta = stats["cpu_stats"]["cpu_usage"]["total_usage"] - stats["precpu_stats"]["cpu_usage"]["total_usage"]
        system_delta = stats["cpu_stats"]["system_cpu_usage"] - stats["precpu_stats"]["system_cpu_usage"]
        if system_delta > 0.0:
            return (cpu_delta / system_delta) * len(stats["cpu_stats"]["cpu_usage"]["percpu_usage"]) * 100.0
        return 0.0

    async def _trigger_alert(self, session_id: str, alert_type: str, data: dict):
        """Trigger an alert by calling all registered callbacks."""
        logger.warning(f"Resource alert for session {session_id}: {alert_type} - {data}")
        for callback in self._alert_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(session_id, alert_type, data)
                else:
                    callback(session_id, alert_type, data)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")


# Global instance (will be initialized with sandbox manager)
sandbox_resource_monitor: Optional[SandboxResourceMonitor] = None

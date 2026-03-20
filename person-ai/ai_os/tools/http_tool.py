"""HTTP tool for making HTTP requests."""

import asyncio
import time
from typing import Any, Dict, Optional

import httpx
from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema


class HttpTool(Tool):
    """Make HTTP requests."""

    def __init__(self):
        super().__init__(
            name="http",
            description="Make HTTP requests",
            required_scope="http"
        )
        self.timeout_seconds = 30.0
        self.logger = logger.bind(tool="http")

    async def execute(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        data: Any = None,
        json: Any = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> ToolResult:
        """Make an HTTP request.

        Args:
            url: URL to request
            method: HTTP method (GET, POST, PUT, DELETE, etc.)
            headers: Optional headers to include
            data: Form data to send
            json: JSON data to send
            timeout: Optional timeout override

        Returns:
            ToolResult with response data
        """
        import structlog
        logger = structlog.get_logger()
        
        effective_timeout = timeout or self.timeout_seconds
        start_time = time.time()

        try:
            async with httpx.AsyncClient(timeout=effective_timeout) as client:
                response = await client.request(
                    method=method.upper(),
                    url=url,
                    headers=headers or {},
                    data=data,
                    json=json
                )
                
                # Try to decode as text, fallback to binary representation
                try:
                    content = response.text
                except Exception:
                    content = str(response.content)

            duration_ms = (time.time() - start_time) * 1000

            return ToolResult(
                success=200 <= response.status_code < 300,
                output=f"Status: {response.status_code}\n{content}",
                error="" if 200 <= response.status_code < 300 else f"HTTP {response.status_code}",
                duration_ms=duration_ms
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL to request"
                    },
                    "method": {
                        "type": "string",
                        "description": "HTTP method (GET, POST, PUT, DELETE, etc.)",
                        "default": "GET"
                    },
                    "headers": {
                        "type": "object",
                        "description": "Optional headers to include",
                        "additionalProperties": {"type": "string"}
                    },
                    "data": {
                        "type": "string",
                        "description": "Form data to send"
                    },
                    "json": {
                        "type": "object",
                        "description": "JSON data to send"
                    },
                    "timeout": {
                        "type": "number",
                        "description": "Timeout in seconds"
                    }
                },
                "required": ["url"]
            },
            required_scope=self.required_scope
        )

    def validate_input(self, **kwargs) -> list[str]:
        errors = []
        if "url" not in kwargs:
            errors.append("'url' is required")
        elif not isinstance(kwargs["url"], str):
            errors.append("'url' must be a string")
        if "method" in kwargs and not isinstance(kwargs["method"], str):
            errors.append("'method' must be a string")
        if "headers" in kwargs and not isinstance(kwargs["headers"], dict):
            errors.append("'headers' must be a dictionary")
        if "data" in kwargs and not isinstance(kwargs["data"], str):
            errors.append("'data' must be a string")
        if "json" in kwargs and not isinstance(kwargs["json"], dict):
            errors.append("'json' must be a dictionary")
        if "timeout" in kwargs and not isinstance(kwargs["timeout"], (int, float)):
            errors.append("'timeout' must be a number")
        return errors
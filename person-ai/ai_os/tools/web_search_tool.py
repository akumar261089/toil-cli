"""Web search tool for searching the internet."""

import asyncio
import time
from typing import Any, Dict, List, Optional

import httpx
from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema


class WebSearchTool(Tool):
    """Search the web using a search API."""

    def __init__(self, api_key: Optional[str] = None, api_url: str = "https://api.tavily.com/search"):
        super().__init__(
            name="web_search",
            description="Search the web for information",
            required_scope="web_search"
        )
        self.api_key = api_key
        self.api_url = api_url
        self.timeout_seconds = 30.0
        self.logger = logger.bind(tool="web_search")

    async def execute(
        self,
        query: str,
        max_results: int = 5,
        **kwargs
    ) -> ToolResult:
        """Search the web.

        Args:
            query: Search query
            max_results: Maximum number of results to return

        Returns:
            ToolResult with search results
        """
        import structlog
        logger = structlog.get_logger()
        
        start_time = time.time()

        try:
            if not self.api_key:
                # For demo purposes, return mock results
                # In production, this would call a real search API
                mock_results = [
                    {
                        "title": f"Result {i+1} for '{query}'",
                        "url": f"https://example.com/result/{i+1}",
                        "content": f"This is mock content for result {i+1} related to the query: {query}"
                    }
                    for i in range(min(max_results, 3))
                ]
                
                duration_ms = (time.time() - start_time) * 1000
                
                return ToolResult(
                    success=True,
                    output=str(mock_results),  # In practice, this would be structured data
                    duration_ms=duration_ms
                )

            # Real implementation would call the search API
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "query": query,
                "max_results": max_results,
                "include_answer": True,
                "include_raw_content": False
            }

            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(self.api_url, json=payload, headers=headers)
                response.raise_for_status()
                result = response.json()

            duration_ms = (time.time() - start_time) * 1000

            return ToolResult(
                success=True,
                output=str(result),  # In practice, this would be structured data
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
                    "query": {
                        "type": "string",
                        "description": "Search query"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 5
                    }
                },
                "required": ["query"]
            },
            required_scope=self.required_scope
        )

    def validate_input(self, **kwargs) -> list[str]:
        errors = []
        if "query" not in kwargs:
            errors.append("'query' is required")
        elif not isinstance(kwargs["query"], str):
            errors.append("'query' must be a string")
        if "max_results" in kwargs and not isinstance(kwargs["max_results"], int):
            errors.append("'max_results' must be an integer")
        return errors
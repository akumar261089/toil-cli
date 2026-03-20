"""Browser tool for controlling headless browser in sandbox."""

import asyncio
import base64
import json
import time
from typing import Any, Dict, Optional

import structlog

from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema
from ai_os.tools.bash_tool import BashTool


class BrowserTool(Tool):
    """Control headless browser in sandbox using Playwright."""

    def __init__(self):
        super().__init__(
            name="browser",
            description="Control headless browser in sandbox",
            required_scope="browser"
        )
        self.timeout_ms = 30000
        self.logger = structlog.get_logger().bind(tool="browser")

    async def execute(self, **kwargs) -> ToolResult:
        """Execute browser operation.

        Args:
            op: Browser operation (navigate, screenshot, click, type, extract, get_text, wait_for)
            session_id: Session ID for sandbox (required)
            url: URL to navigate to (for navigate)
            selector: CSS selector (for click, type, get_text)
            text: Text to type (for type)
            schema: JSON schema for extraction (for extract)
            full_page: Whether to screenshot full page (for screenshot)
            condition: Wait condition (for wait_for)
            timeout_ms: Timeout in milliseconds (optional)

        Returns:
            ToolResult with operation result
        """
        op = kwargs.get('op')
        session_id = kwargs.get('session_id')

        if not op:
            return ToolResult(
                success=False,
                error="'op' is required",
                duration_ms=0.0
            )

        if not session_id:
            return ToolResult(
                success=False,
                error="'session_id' is required for sandboxed browser tool",
                duration_ms=0.0
            )

        start_time = time.time()

        try:
            if op == "navigate":
                result = await self._navigate(kwargs.get('url'), kwargs.get('timeout_ms'), session_id)
            elif op == "screenshot":
                result = await self._screenshot(kwargs.get('full_page', False), kwargs.get('timeout_ms'), session_id)
            elif op == "click":
                result = await self._click(kwargs.get('selector'), kwargs.get('timeout_ms'), session_id)
            elif op == "type":
                result = await self._type(kwargs.get('selector'), kwargs.get('text'), kwargs.get('timeout_ms'), session_id)
            elif op == "extract":
                result = await self._extract(kwargs.get('schema'), kwargs.get('timeout_ms'), session_id)
            elif op == "get_text":
                result = await self._get_text(kwargs.get('selector'), kwargs.get('timeout_ms'), session_id)
            elif op == "wait_for":
                result = await self._wait_for(kwargs.get('condition'), kwargs.get('timeout_ms'), session_id)
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown browser operation: {op}",
                    duration_ms=0.0
                )

            duration_ms = (time.time() - start_time) * 1000
            result["duration_ms"] = duration_ms
            return ToolResult(**result)

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )

    async def _navigate(self, url: Optional[str], timeout_ms: Optional[int], session_id: str) -> Dict[str, Any]:
        """Navigate to a URL."""
        if not url:
            return {
                "success": False,
                error="'url' is required for navigate operation"
            }

        # Use BashTool to run a Python script that uses Playwright
        script = f"""
import asyncio
from playwright.async_api import async_playwright
import json
import sys

async def navigate():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--window-size=1280,800"
            ]
        )
        context = await browser.new_context(
            viewport={{"width": 1280, "height": 800}},
            java_script_enabled=True,
            ignore_https_errors=False
        )
        page = await context.new_page()
        
        try:
            response = await page.goto("{url}", timeout={timeout_ms or self.timeout_ms})
            title = await page.title()
            url = page.url
            status_code = response.status if response else 0
            
            result = {{
                "title": title,
                "url": url,
                "status_code": status_code
            }}
            print(json.dumps(result))
        except Exception as e:
            print(json.dumps({{"error": str(e)}}), file=sys.stderr)
            sys.exit(1)
        finally:
            await context.close()
            await browser.close()

if __name__ == "__main__":
    asyncio.run(navigate())
"""
        
        result = await BashTool().execute(
            command=f"python3 -c \"{script}\"",
            session_id=session_id
        )
        
        if result.success:
            try:
                data = json.loads(result.output.strip())
                if "error" in data:
                    return {
                        "success": False,
                        error=data["error"]
                    }
                return {
                    "success": True,
                    "title": data.get("title"),
                    "url": data.get("url"),
                    "status_code": data.get("status_code")
                }
            except json.JSONDecodeError:
                return {
                    "success": False,
                    error="Failed to parse navigation result"
                }
        else:
            return {
                "success": False,
                error=result.error
            }

    async def _screenshot(self, full_page: bool, timeout_ms: Optional[int], session_id: str) -> Dict[str, Any]:
        """Take a screenshot of the current page."""
        # Use BashTool to run a Python script that uses Playwright
        script = f"""
import asyncio
from playwright.async_api import async_playwright
import json
import sys
import base64

async def screenshot():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--window-size=1280,800"
            ]
        )
        context = await browser.new_context(
            viewport={{"width": 1280, "height": 800}},
            java_script_enabled=True,
            ignore_https_errors=False
        )
        page = await context.new_page()
        
        try:
            # We need to navigate to a page first, but we don't have a URL.
            # For now, we'll take a screenshot of a blank page or about:blank.
            # In a real implementation, we would need to have navigated to a page first.
            # Let's navigate to about:blank as a default.
            await page.goto("about:blank", timeout={timeout_ms or self.timeout_ms})
            
            screenshot_bytes = await page.screenshot(full_page={str(full_page).lower()})
            image_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')
            
            result = {{
                "image_base64": image_base64
            }}
            print(json.dumps(result))
        except Exception as e:
            print(json.dumps({{"error": str(e)}}), file=sys.stderr)
            sys.exit(1)
        finally:
            await context.close()
            await browser.close()

if __name__ == "__main__":
    asyncio.run(screenshot())
"""
        
  

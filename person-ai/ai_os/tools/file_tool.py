"""File tool for reading and writing files in sandbox."""

import asyncio
import os
from typing import Any, Dict, List, Optional

import structlog

from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema
from ai_os.tools.bash_tool import BashTool


class FileTool(Tool):
    """Unified file tool for sandboxed file operations."""

    def __init__(self):
        super().__init__(
            name="file",
            description="Read, write, search, and list files in sandbox",
            required_scope="filesystem"
        )
        self.bash_tool = BashTool()
        self.logger = structlog.get_logger().bind(tool="file")

    async def execute(self, **kwargs) -> ToolResult:
        """Execute file operation.

        Args:
            op: Operation to perform (read, write, search, tree)
            path: File path (relative to /workspace)
            content: Content to write (for write operation)
            pattern: Search pattern (for search operation)
            max_depth: Maximum depth for tree operation (default: 5)
            session_id: Session ID for sandbox (required)

        Returns:
            ToolResult with operation result
        """
        op = kwargs.get('op')
        path = kwargs.get('path')
        content = kwargs.get('content')
        pattern = kwargs.get('pattern')
        max_depth = kwargs.get('max_depth', 5)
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
                error="'session_id' is required for sandboxed file tool",
                duration_ms=0.0
            )

        # Validate path (no traversal, no null bytes)
        if path is not None:
            if '\x00' in path:
                return ToolResult(
                    success=False,
                    error="Path contains null bytes",
                    duration_ms=0.0
                )
            # Prevent path traversal
            if '..' in path.split('/'):
                return ToolResult(
                    success=False,
                    error="Path traversal not allowed",
                    duration_ms=0.0
                )

        start_time = time.time()

        try:
            if op == "read":
                result = await self._read(path, session_id)
            elif op == "write":
                result = await self._write(path, content, session_id)
            elif op == "search":
                result = await self._search(pattern, path, session_id)
            elif op == "tree":
                result = await self._tree(path, max_depth, session_id)
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown operation: {op}",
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

    async def _read(self, path: str, session_id: str) -> Dict[str, Any]:
        """Read file content using BashTool cat command."""
        if not path:
            return {
                "success": False,
                error="'path' is required for read operation"
            }

        # Use BashTool to execute cat command
        result = await self.bash_tool.execute(
            command=f"cat '{path}'",
            session_id=session_id
        )

        if result.success:
            return {
                "success": True,
                "content": result.output,
                "size_bytes": len(result.output.encode('utf-8')),
                "last_modified": None  # TODO: get from stat command
            }
        else:
            return {
                "success": False,
                error=result.error
            }

    async def _write(self, path: str, content: str, session_id: str) -> Dict[str, Any]:
        """Write file content using atomic write pattern."""
        if not path:
            return {
                "success": False,
                error="'path' is required for write operation"
            }
        if content is None:
            return {
                "success": False,
                error="'content' is required for write operation"
            }

        # Create parent directories
        dir_path = os.path.dirname(path)
        if dir_path:
            await self.bash_tool.execute(
                command=f"mkdir -p '{dir_path}'",
                session_id=session_id
            )

        # Atomic write: write to temp file then rename
        temp_path = f"{path}.tmp"
        try:
            # Write to temp file
            await self.bash_tool.execute(
                command=f"cat > '{temp_path}' << 'EOF'\n{content}\nEOF",
                session_id=session_id
            )
            # Atomic rename
            await self.bash_tool.execute(
                command=f"mv '{temp_path}' '{path}'",
                session_id=session_id
            )

            return {
                "success": True,
                "bytes_written": len(content.encode('utf-8')),
                "path_created": True
            }
        except Exception as e:
            # Clean up temp file on error
            try:
                await self.bash_tool.execute(
                    command=f"rm -f '{temp_path}'",
                    session_id=session_id
                )
            except:
                pass
            raise e

    async def _search(self, pattern: str, path: str, session_id: str) -> Dict[str, Any]:
        """Search for pattern using ripgrep."""
        if not pattern:
            return {
                "success": False,
                error="'pattern' is required for search operation"
            }

        # Default to current directory if path not provided
        search_path = path if path else "."

        # Use BashTool to execute ripgrep command
        result = await self.bash_tool.execute(
            command=f"rg --json '{pattern}' '{search_path}'",
            session_id=session_id
        )

        if result.success:
            # Parse ripgrep JSON output
            import json
            matches = []
            for line in result.output.strip().split('\n'):
                if line:
                    try:
                        match_data = json.loads(line)
                        if match_data.get('type') == 'match':
                            match = match_data['data']
                            matches.append({
                                "file": match['path']['text'],
                                "line": match['line_number'],
                                "column": match['bytes'][0] + 1,  # 1-indexed column
                                "content": match['lines']['text']
                            })
                    except (json.JSONDecodeError, KeyError):
                        pass  # Skip invalid lines

            return {
                "success": True,
                "matches": matches
            }
        else:
            return {
                "success": False,
                error=result.error
            }

    async def _tree(self, path: str, max_depth: int, session_id: str) -> Dict[str, Any]:
        """List directory tree using find command."""
        # Default to current directory if path not provided
        tree_path = path if path else "."

        # Use BashTool to execute find command
        result = await self.bash_tool.execute(
            command=f"find '{tree_path}' -maxdepth {max_depth} | head -200",
            session_id=session_id
        )

        if result.success:
            # Parse find output into File

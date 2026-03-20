"""Git tool for executing git commands in sandbox."""

import asyncio
import time
from typing import Any, Dict, List, Optional

import structlog

from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema
from ai_os.tools.bash_tool import BashTool
from ai_os.tools.http_tool import HttpTool


class GitTool(Tool):
    """Execute git commands in sandbox."""

    def __init__(self):
        super().__init__(
            name="git",
            description="Execute git commands in sandbox",
            required_scope="git"
        )
        self.bash_tool = BashTool()
        self.http_tool = HttpTool()
        self.logger = structlog.get_logger().bind(tool="git")

    async def execute(self, **kwargs) -> ToolResult:
        """Execute git command.

        Args:
            op: Git operation (init, clone, status, log, branch, add, commit, diff, push, create_pr)
            session_id: Session ID for sandbox (required)
            scopes: List of permission scopes (for checking permissions)
            Other op-specific args:
                url: for clone
                dest: for clone destination
                name: for branch name
                files: for add (list of strings) or None for all
                message: for commit
                remote: for push (default: "origin")
                branch: for push/branch/checkout
                title: for create_pr
                body: for create_pr
                base: for create_pr (default: "main")

        Returns:
            ToolResult with operation result
        """
        op = kwargs.get('op')
        session_id = kwargs.get('session_id')
        scopes = kwargs.get('scopes', [])

        if not op:
            return ToolResult(
                success=False,
                error="'op' is required",
                duration_ms=0.0
            )

        if not session_id:
            return ToolResult(
                success=False,
                error="'session_id' is required for sandboxed git tool",
                duration_ms=0.0
            )

        start_time = time.time()

        try:
            if op == "init":
                result = await self._init(session_id)
            elif op == "clone":
                result = await self._clone(kwargs.get('url'), kwargs.get('dest'), session_id)
            elif op == "status":
                result = await self._status(session_id)
            elif op == "log":
                result = await self._log(kwargs.get('n', 10), session_id)
            elif op == "branch":
                result = await self._branch(kwargs.get('name'), session_id)
            elif op == "add":
                result = await self._add(kwargs.get('files'), session_id)
            elif op == "commit":
                result = await self._commit(kwargs.get('message'), session_id)
            elif op == "diff":
                result = await self._diff(kwargs.get('staged', False), session_id)
            elif op == "push":
                # Check for PUSH_ALLOWED scope
                if "PUSH_ALLOWED" not in scopes:
                    return ToolResult(
                        success=False,
                        error="Missing PUSH_ALLOWED scope for push operation",
                        duration_ms=0.0
                    )
                result = await self._push(kwargs.get('remote', 'origin'), kwargs.get('branch'), session_id)
            elif op == "create_pr":
                result = await self._create_pr(kwargs.get('title'), kwargs.get('body'), kwargs.get('base', 'main'), session_id)
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown git operation: {op}",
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

    async def _init(self, session_id: str) -> Dict[str, Any]:
        """Initialize git repository."""
        result = await self.bash_tool.execute(
            command="git init",
            session_id=session_id
        )
        if result.success:
            return {
                "success": True,
                "output": result.output
            }
        else:
            return {
                "success": False,
                error=result.error
            }

    async def _clone(self, url: Optional[str], dest: Optional[str], session_id: str) -> Dict[str, Any]:
        """Clone a repository."""
        if not url:
            return {
                "success": False,
                error="'url' is required for clone operation"
            }

        dest_flag = f" '{dest}'" if dest else ""
        result = await self.bash_tool.execute(
            command=f"git clone '{url}'{dest_flag}",
            session_id=session_id
        )
        if result.success:
            return {
                "success": True,
                "output": result.output
            }
        else:
            return {
                "success": False,
                error=result.error
            }

    async def _status(self, session_id: str) -> Dict[str, Any]:
        """Get git status."""
        result = await self.bash_tool.execute(
            command="git status --porcelain",
            session_id=session_id
        )
        if result.success:
            # Parse the porcelain output
            staged = []
            unstaged = []
            untracked = []
            for line in result.output.strip().split('\n'):
                if not line:
                    continue
                index_status = line[0]
                worktree_status = line[1]
                filepath = line[3:]
                if index_status != ' ':
                    staged.append(filepath)
                if worktree_status != ' ':
                    unstaged.append(filepath)
                if index_status == '?' and worktree_status == '?':
                    untracked.append(filepath)

            return {
                "success": True,
                "staged": staged,
                "unstaged": unstaged,
                "untracked": untracked
            }
        else:
            return {
                "success": False,
                error=result.error
            }

    async def _log(self, n: int, session_id: str) -> Dict[str, Any]:
        """Get git log."""
        result = await self.bash_tool.execute(
            command=f"git log -n {n} --pretty=format:'%H|||%s|||%an|||%ad' --date=short",
            session_id=session_id
        )
        if result.success:
            commits = []
            for line in result.output.strip().split('\n'):
                if not line:
                    continue
                parts = line.split('|||', 3)
                if len(parts) == 4:
                    commits.append({
                        "sha": parts[0],
                        "message": parts[1],
                        "author": parts[2],
                        "date": parts[3]
                    })
            return {
                "success": True,
                "commits": commits
            }
        else:
            return {
                "success": False,
                error=result.error
            }

    async def _branch(self, name: Optional[str], session_id: str) -> Dict[str, Any]:
        """Create and checkout a new branch."""
        if not name:
            return {
                "success": False,
                error="'name' is required for branch operation"
            }

        # TODO: Validate branch name against convention (feature/, fix/, etc.)
        # For now, we'll just create the branch.

        result = await self.bash_tool.execute(
            command=f"git checkout -b '{name}'",
            session_id=session_id
        )
        if re

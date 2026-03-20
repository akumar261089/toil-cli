"""AST tool for parsing source code using tree-sitter."""

import asyncio
import json
import os
from typing import Any, Dict, List, Optional

import structlog

from ai_os.core.model_adapters import Tool, ToolResult, ToolSchema
from ai_os.tools.bash_tool import BashTool


class ASTTool(Tool):
    """Parse source code and extract AST information using tree-sitter."""

    def __init__(self):
        super().__init__(
            name="ast",
            description="Parse source code and extract AST information using tree-sitter",
            required_scope="ast"
        )
        self.bash_tool = BashTool()
        self.logger = structlog.get_logger().bind(tool="ast")

    async def execute(self, **kwargs) -> ToolResult:
        """Execute AST operation.

        Args:
            op: Operation to perform (parse, find_function, get_dependencies)
            session_id: Session ID for sandbox (required)
            path: File path to parse
            language: Programming language (default: "python")
            name: Function name to find (for find_function)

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
                error="'session_id' is required for sandboxed AST tool",
                duration_ms=0.0
            )

        start_time = asyncio.get_event_loop().time()

        try:
            if op == "parse":
                result = await self._parse(
                    kwargs.get('path'),
                    kwargs.get('language', 'python'),
                    session_id
                )
            elif op == "find_function":
                result = await self._find_function(
                    kwargs.get('name'),
                    kwargs.get('path'),
                    session_id
                )
            elif op == "get_dependencies":
                result = await self._get_dependencies(
                    kwargs.get('path'),
                    session_id
                )
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown AST operation: {op}",
                    duration_ms=0.0
                )

            duration_ms = (asyncio.get_event_loop().time() - start_time) * 1000
            result["duration_ms"] = duration_ms
            return ToolResult(**result)

        except Exception as e:
            duration_ms = (asyncio.get_event_loop().time() - start_time) * 1000
            return ToolResult(
                success=False,
                error=str(e),
                duration_ms=duration_ms
            )

    async def _parse(self, path: Optional[str], language: str, session_id: str) -> Dict[str, Any]:
        """Parse a file and return AST summary."""
        if not path:
            return {
                "success": False,
                error="'path' is required for parse operation"
            }

        # We'll use a Python script that uses tree-sitter to parse the file and extract the required information.
        # Since we cannot directly use tree-sitter in a subprocess easily, we'll write a temporary Python script and run it.

        # However, note that we are already in a Python environment (the agent's environment) and we have tree-sitter installed.
        # We can try to import tree-sitter and use it directly, but we are in a tool that might be called from anywhere.
        # For simplicity and to avoid dependency issues, we'll use the bash tool to run a Python script that uses tree-sitter.

        # We'll check if tree-sitter is available by trying to import it in a Python one-liner.

        # Let's create a Python script that:
        #   1. Imports tree_sitter and the language (if language is python, we try to load the Python language)
        #   2. Parses the file at the given path
        #   3. Extracts functions, classes, and imports
        #   4. Returns a JSON string with the results.

        # We'll assume the language is Python for now, as per the spec.

        # If the language is not Python, we return an error (since we only support Python in this implementation).

        if language != "python":
            return {
                "success": False,
                error=f"Language '{language}' is not supported for AST parsing. Only 'python' is supported."
            }

        # We'll use the bash tool to run a Python script.
        script = '''
import sys
import json
sys.path.insert(0, ".")  # Ensure we can import from current directory

try:
    from tree_sitter import Language, Parser
except ImportError:
    print(json.dumps({"error": "tree_sitter package is not available"}))
    sys.exit(1)

try:
    # Try to load the Python language
    # We assume the language is built and available. If not, we try to load from the default location.
    # We can also build it if necessary, but for simplicity we assume it's installed via pip.
    # The tree_sitter package does not include the languages by default, so we need to have the language library.
    # We can use the `tree_sitter_languages` package if installed, or we can try to load from a known location.
    # Since we installed tree-sitter via pip, we don't have the language library. We need to install tree-sitter-languages as well.
    # Let's check if we can import tree_sitter_languages.
    try:
        import tree_sitter_languages
        # Get the Python language
        PYTHON_LANGUAGE = tree_sitter_languages.Language("python")
    except ImportError:
        # If we don't have tree_sitter_languages, we try to load the language from a .so file.
        # This is more complex and we don't have the .so file. We'll return an error.
        print(json.dumps({"error": "Python language for tree-sitter is not available. Please install tree-sitter-languages."}))
        sys.exit(1)

    # Set up the parser
    parser = Parser()
    parser.set_language(PYTHON_LANGUAGE)

    # Read the file
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        code = f.read()

    # Parse the code
    tree = parser.parse(bytes(code, "utf8"))

    # Define query strings for functions, classes, and imports
    # We use the S-expression syntax for tree-sitter queries.
    # These queries are for Python and might need adjustment for other languages.
    QUERY = '''
        [
            (function_definition) @function
            (class_definition) @class
            (import_statement) @import
            (import_from_statement) @import_from
        ]
    '''

    # Compile the query
    query = PYTHON_LANGUAGE.query(QUERY)

    # Execute the query
    captures = query.exec(tree.root_node)

    # Process captures
    functions = []
    classes = []
    imports = []

    # We need to map the capture names to the nodes.
    # The query returns a list of (node, capture_name) tuples.
    for node, capture_name in captures:
        if capture_name == "function":
            # Extract function details
            # We'll get the function name, parameters, return type, and docstring.
            # For simplicity, we'll extract the name and the text of the function.
            # We can improve this by extracting more details.
            name_node = node.child_by_field_name("name")
            name = name_node.text.decode("utf8") if name_node else "<anonymous>"
            # We'll get the start point (line, column) for the function
            start_point = node.start_point
            functions.append({
                "name": name,
                "file": sys.argv[1],
                "line": start_point[0] + 1,  # Convert to 1-indexed line number
                # We'll leave the other fields empty for now
                "parameters": [],
                "return_type": None,
                "docstring": None
            })
  

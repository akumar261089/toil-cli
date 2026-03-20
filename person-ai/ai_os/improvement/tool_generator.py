"""Tool generator for Phase 6 self-improvement.

Implements ToolGenerator for generating new tools from detected gaps.
"""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import structlog

from ai_os.core.model_router import ModelRouter, TaskType
from ai_os.improvement.gap_detector import ToolGap
from ai_os.tools.executor import ToolExecutor
from ai_os.tools.base import Tool, ToolResult

logger = structlog.get_logger()


@dataclass
class GeneratedTool:
    """Generated tool ready for testing and validation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    gap_id: str = ""  # ID of the ToolGap that generated this tool
    file_path: str = ""  # Path to the generated tool file
    source_code: str = ""  # Source code of the tool
    status: str = "draft"  # draft, test_failed, invalid, blocked, active
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    test_results: Optional[Dict[str, Any]] = None
    validation_results: Optional[Dict[str, Any]] = None


class ToolGenerator:
    """Generates new tools from detected gaps using LLM."""
    
    def __init__(
        self,
        model_router: ModelRouter,
        tools_directory: str = "ai_os/tools/generated"
    ):
        """Initialize tool generator.
        
        Args:
            model_router: Router for LLM calls
            tools_directory: Directory to save generated tools
        """
        self.model_router = model_router
        self.tools_directory = Path(tools_directory)
        self.tools_directory.mkdir(parents=True, exist_ok=True)
        self.logger = logger.bind(component="tool_generator")
    
    async def generate(self, gap: ToolGap) -> GeneratedTool:
        """Generate a new tool from a tool gap.
        
        Args:
            gap: ToolGap to generate tool for
            
        Returns:
            GeneratedTool with source code
        """
        self.logger.info(
            "Generating tool from gap",
            gap_id=gap.id,
            gap_description=gap.description[:100] + "..." if len(gap.description) > 100 else gap.description
        )
        
        # Generate tool implementation via LLM
        source_code = await self._generate_tool_source(gap)
        
        # Create tool file name
        tool_name = self._generate_tool_name(gap.description)
        file_path = self.tools_directory / f"{tool_name}.py"
        
        # Write source code to file
        with open(file_path, 'w') as f:
            f.write(source_code)
        
        # Basic syntax validation
        syntax_valid = await self._validate_syntax(file_path)
        if not syntax_valid:
            self.logger.warning(
                "Generated tool has syntax errors",
                gap_id=gap.id,
                file_path=str(file_path)
            )
            # Still create the tool but mark for validation to catch this
        
        # Create generated tool object
        generated_tool = GeneratedTool(
            name=tool_name,
            description=gap.description,
            gap_id=gap.id,
            file_path=str(file_path),
            source_code=source_code,
            status="draft" if syntax_valid else "invalid"
        )
        
        self.logger.info(
            "Tool generated successfully",
            tool_id=generated_tool.id,
            tool_name=tool_name,
            file_path=str(file_path),
            status=generated_tool.status
        )
        
        return generated_tool
    
    async def _generate_tool_source(self, gap: ToolGap) -> str:
        """Generate tool source code using LLM.
        
        Args:
            gap: ToolGap to generate tool for
            
        Returns:
            Source code string for the tool
        """
        # Create prompt for tool generation
        prompt = self._create_tool_generation_prompt(gap)
        
        # Generate code using model router
        try:
            response = await self.model_router.generate(
                TaskType.CODING,
                prompt,
                max_tokens=2000,
                temperature=0.2  # Low temperature for more deterministic code
            )
            
            # Extract code from response (assuming it returns JSON with text field)
            if hasattr(response, 'text'):
                source_code = response.text
            elif isinstance(response, dict) and 'text' in response:
                source_code = response['text']
            else:
                source_code = str(response)
                
        except Exception as e:
            self.logger.error(
                "Failed to generate tool source with LLM",
                error=str(e),
                gap_id=gap.id
            )
            # Fallback to template-based generation
            source_code = self._generate_template_tool(gap)
        
        # Ensure the code follows the Tool ABC interface
        source_code = self._ensure_tool_interface(source_code, gap)
        
        return source_code
    
    def _create_tool_generation_prompt(self, gap: ToolGap) -> str:
        """Create prompt for LLM to generate tool code.
        
        Args:
            gap: ToolGap to generate tool for
            
        Returns:
            Prompt string
        """
        return f"""
You are an expert Python developer tasked with creating a new tool for an AI operating system.

TOOL GAP DESCRIPTION:
{gap.description}

REQUIREMENTS:
1. Create a Python class that inherits from the Tool ABC (Abstract Base Class)
2. Implement the execute method that takes inputs and returns a ToolResult
3. The tool should address the gap described above
4. Follow the existing codebase patterns and conventions
5. Include proper error handling and logging
6. Make the tool robust and well-documented

EXISTING TOOL INTERFACE (for reference):
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional
from datetime import datetime

@dataclass
class ToolResult:
    success: bool
    output: Any
    error: Optional[str] = None
    execution_time_ms: int = 0
    tool_id: str = ""
    # ... other fields

class Tool(ABC):
    def __init__(self, tool_id: str):
        self.tool_id = tool_id
    
    @abstractmethod
    async def execute(self, inputs: Dict[str, Any]) -> ToolResult:
        """Execute the tool with given inputs."""
        pass

Generate ONLY the Python code for the new tool, including necessary imports and the class definition.
Make sure the tool is self-contained and can be imported and used immediately.
"""
    
    def _generate_template_tool(self, gap: ToolGap) -> str:
        """Generate a basic tool from template when LLM fails.
        
        Args:
            gap: ToolGap to generate tool for
            
        Returns:
            Template-based tool source code
        """
        tool_name = self._generate_tool_name(gap.description)
        class_name = ''.join(word.capitalize() for word in tool_name.split('_'))
        
        return f'''"""
{self._generate_tool_description(gap.description)}
Generated from gap: {gap.id}
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, Optional
import structlog

from ai_os.tools.base import Tool, ToolResult

logger = structlog.get_logger()


@dataclass
class {class_name}Result:
    """Result of executing {class_name}."""
    success: bool = False
    output: Any = None
    error: Optional[str] = None
    execution_time_ms: int = 0
    tool_id: str = ""
    # Add domain-specific result fields here


class {class_name}(Tool):
    """{self._generate_tool_description(gap.description)}."""
    
    def __init__(self):
        super().__init__(tool_id="{tool_name}")
        self.logger = logger.bind(component="{tool_name}")
    
 

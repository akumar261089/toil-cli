"""Skill registry for managing skill definitions."""

from __future__ import annotations

import asyncio
import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Any
import structlog
from datetime import datetime

from .base import SkillResult, ModelCallStep, ToolCallStep, SkillCallStep, SkillSpec, SkillStepType

logger = structlog.get_logger()


# Union type for skill steps
SkillStep = ModelCallStep | ToolCallStep | SkillCallStep


class SkillRegistry:
    """Registry for skill specifications."""
    
    def __init__(self):
        """Initialize the skill registry."""
        self._skills: Dict[str, Dict[str, SkillSpec]] = {}  # name -> version -> spec
        self._latest: Dict[str, SkillSpec] = {}  # name -> latest spec
        self._lock = asyncio.Lock()
        self._log = logger.bind(component="skill_registry")
    
    async def load_from_dir(self, path: Path) -> None:
        """Load all skill YAML files from a directory.
        
        Args:
            path: Directory path to scan for skill YAML files
        """
        if not path.exists():
            self._log.warning("skill_path_not_found", path=str(path))
            return
        
        yaml_files = list(path.glob("*.yaml")) + list(path.glob("*.yml"))
        self._log.info("loading_skills_from_dir", path=str(path), count=len(yaml_files))
        
        for yaml_file in yaml_files:
            try:
                await self._load_skill_file(yaml_file)
            except Exception as e:
                self._log.error(
                    "failed_to_load_skill",
                    file=str(yaml_file),
                    error=str(e)
                )
    
    async def _load_skill_file(self, file_path: Path) -> None:
        """Load a single skill YAML file.
        
        Args:
            file_path: Path to the skill YAML file
        """
        with open(file_path, 'r') as f:
            data = yaml.safe_load(f)
        
        # Validate required fields
        required_fields = ["name", "version", "description", "inputs", "outputs", "steps"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field '{field}' in skill {file_path}")
        
        # Create SkillSpec
        spec = SkillSpec(
            skill_id=data.get("skill_id", data["name"]),
            name=data["name"],
            version=data["version"],
            description=data.get("description", ""),
            inputs=data.get("inputs", {}),
            outputs=data.get("outputs", {}),
            steps=self._parse_steps(data.get("steps", [])),
            tags=data.get("tags", []),
            required_permissions=data.get("required_permissions", []),
            estimated_cost_usd=data.get("estimated_cost_usd", 0.0),
            average_duration_ms=data.get("average_duration_ms", 0),
            cacheable=data.get("cacheable", True),
            composable=data.get("composable", True)
        )
        
        # Register the skill
        await self.register(spec)
        
        self._log.info(
            "skill_loaded",
            name=spec.name,
            version=spec.version,
            steps=len(spec.steps)
        )

    def _parse_steps(self, steps_data: List[Dict[str, Any]]) -> List[SkillStep]:
         """Parse skill steps from YAML data.
         
         Args:
             steps_data: List of step dictionaries from YAML
             
         Returns:
             List of parsed SkillStep objects
         """
         steps = []
         for step_data in steps_data:
             step_type = step_data.get("type")
             if step_type == "model_call":
                 steps.append(ModelCallStep(
                     id=step_data.get("id", ""),
                     model_task_type=step_data.get("model_task_type", ""),
                     template=step_data.get("template", ""),
                     inputs=step_data.get("inputs", {}),
                     outputs_to=step_data.get("outputs_to", "")
                 ))
             elif step_type == "tool_call":
                 steps.append(ToolCallStep(
                     id=step_data.get("id", ""),
                     tool_id=step_data.get("tool_id", ""),
                     inputs=step_data.get("inputs", {}),
                     outputs_to=step_data.get("outputs_to", "")
                 ))
             elif step_type == "skill_call":
                 steps.append(SkillCallStep(
                     id=step_data.get("id", ""),
                     skill_id=step_data.get("skill", ""),
                     skill_version=step_data.get("version", "latest"),
                     inputs=step_data.get("inputs", {}),
                     outputs_to=step_data.get("outputs_to", "")
                 ))
             else:
                 raise ValueError(f"Unknown step type: {step_type}")
         return steps
    
    async def register(self, spec: SkillSpec) -> None:
        """Register a skill specification.
        
        Args:
            spec: Skill specification to register
        """
        async with self._lock:
            if spec.name not in self._skills:
                self._skills[spec.name] = {}
            
            self._skills[spec.name][spec.version] = spec
            
            # Update latest version if this is newer
            if (spec.name not in self._latest or 
                self._is_newer_version(spec.version, self._latest[spec.name].version)):
                self._latest[spec.name] = spec
    
    def _is_newer_version(self, version1: str, version2: str) -> bool:
        """Compare version strings (simple semver comparison).
        
        Args:
            version1: First version string
            version2: Second version string
            
        Returns:
            True if version1 is newer than version2
        """
        # Simple implementation - in production would use proper semver
        try:
            v1_parts = [int(x) for x in version1.split(".")]
            v2_parts = [int(x) for x in version2.split(".")]
            
            for i in range(max(len(v1_parts), len(v2_parts))):
                v1 = v1_parts[i] if i < len(v1_parts) else 0
                v2 = v2_parts[i] if i < len(v2_parts) else 0
                if v1 != v2:
                    return v1 > v2
            return False  # versions are equal
        except ValueError:
            # Fallback to string comparison
            return version1 > version2
    
    async def get(self, name: str, version: str = "latest") -> Optional[SkillSpec]:
        """Get a skill specification by name and version.
        
        Args:
            name: Skill name
            version: Skill version (defaults to "latest")
            
        Returns:
            Skill specification or None if not found
        """
        async with self._lock:
            if version == "latest":
                return self._latest.get(name)
            
            if name in self._skills:
                return self._skills[name].get(version)
            
            return None
    
    async def list(self, tags: Optional[List[str]] = None) -> List[SkillSpec]:
        """List all skills, optionally filtered by tags.
        
        Args:
            tags: Optional list of tags to filter by
            
        Returns:
            List of skill specifications
        """
        async with self._lock:
            skills = []
            for spec in self._latest.values():
                if tags is None:
                    skills.append(spec)
                else:
                    # Check if skill has all required tags
                    if all(tag in spec.tags for tag in tags):
                        skills.append(spec)
            return skills
    
    async def exists(self, name: str, version: Optional[str] = None) -> bool:
        """Check if a skill exists.
        
        Args:
            name: Skill name
            version: Optional version to check
            
        Returns:
            True if skill exists
        """
        async with self._lock:
            if version is None:
                return name in self._latest
            
            return name in self._skills and version in self._skills[name]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics.
        
        Returns:
            Dictionary with registry stats
        """
        total_skills = len(self._latest)
        total_versions = sum(len(versions) for versions in self._skills.values())
        
        return {
            "total_skills": total_skills,
            "total_versions": total_versions,
            "skills_by_name": {
                name: len(versions) for name, versions in self._skills.items()
            }
        }


class SkillInvoker:
    """Executes skill steps."""
    
    def __init__(self, tool_executor=None, model_router=None, skill_composer=None):
        """Initialize the skill invoker."""
        self._log = logger.bind(component="skill_invoker")
        # Dependencies would be injected in a real implementation
        self._tool_executor = tool_executor
        self._model_router = model_router
        self._skill_composer = skill_composer
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize the skill invoker."""
        # In a real implementation, we would initialize dependencies
        self._initialized = True
        self._log.info("skill_invoker_initialized")
    
    async def execute(self, spec: SkillSpec, inputs: Dict[str, Any]) -> SkillResult:
        """Execute a skill with given inputs.
        
        Args:
            spec: Skill specification to execute
            inputs: Input values for the skill
            
        Returns:
            Skill execution result
        """
        if not self._initialized:
            await self.initialize()
        
        start_time = datetime.utcnow()
        self._log.info("executing_skill", skill=spec.name, version=spec.version)
        
        # Initialize skill state
        skill_state: Dict[str, Any] = {}
        steps_taken = 0
        total_cost = 0.0
        
        try:
            # Execute each step in sequence
            for step in spec.steps:
                steps_taken += 1
                
                if step.type == "model_call":
                    # Handle model call step
                    result = await self._execute_model_call_step(step, skill_state, inputs)
                    skill_state[step.outputs_to] = result
                    
                elif step.type == "tool_call":
                    # Handle tool call step
                    result = await self._execute_tool_call_step(step, skill_state, inputs)
                    skill_state[step.outputs_to] = result
                    
                elif step.type == "skill_call":
                    # Handle skill call step (nested skill)
                    result = await self._execute_skill_call_step(step, skill_state, inputs)
                    skill_state[step.outputs_to] = result
                    
                else:
                    raise ValueError(f"Unknown step type: {step.type}")
            
            # Extract outputs based on spec.outputs
            outputs = {}
            for output_key, output_path in spec.outputs.items():
                # Simple path resolution - in production would use proper JSON path
                if output_path in skill_state:
                    outputs[output_key] = skill_state[output_path]
            
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            return SkillResult(
                outputs=outputs,
                steps_taken=steps_taken,
                cost_usd=total_cost,  # Would be calculated from actual usage
                duration_ms=duration_ms,
                cached=False,
                skill_id=spec.skill_id,
                skill_version=spec.version
            )
            
        except Exception as e:
            self._log.error("skill_execution_failed", skill=spec.name, error=str(e))
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            return SkillResult(
                outputs={},
                steps_taken=steps_taken,
                cost_usd=0.0,
                duration_ms=duration_ms,
                cached=False,
                skill_id=spec.skill_id,
                skill_version=spec.version
            )
    
    async def _execute_model_call_step(self, step: ModelCallStep, skill_state: Dict[str, Any], original_inputs: Dict[str, Any]) -> Any:
        """Execute a model call step."""
        # Resolve inputs - replace placeholders with actual values
        resolved_inputs = {}
        for key, value in step.inputs.items():
            if isinstance(value, str) and value.startswith("{{") and value.endswith("}}"):
                # Handle template variables like {{inputs.param}} or {{step_1.output}}
                template_var = value[2:-2].strip()
                if template_var.startswith("inputs."):
                    param_name = template_var[7:]  # Remove "inputs."
                    resolved_inputs[key] = original_inputs.get(param_name, "")
                elif template_var.startswith("step_"):
                    # Reference to previous step output
                    # In format: step_{step_id}.{output_field}
                    parts = template_var.split(".")
                    if len(parts) >= 2:
                        step_ref = parts[0]  # e.g., "step_1"
                        field_path = ".".join(parts[1:])  # e.g., "output.field"
                        # For simplicity, we'll just look for the step output directly
                        resolved_inputs[key] = skill_state.get(template_var, "")
                    else:
                        resolved_inputs[key] = skill_state.get(template_var, "")
                else:
                    resolved_inputs[key] = skill_state.get(template_var, "")
            else:
                resolved_inputs[key] = value
        
        # In a real implementation, we would call the model router
        # For now, return a placeholder based on the step type
        self._log.info("executing_model_call", step_id=step.id, model_task_type=step.model_task_type)
        
        # Simulate model response based on task type
        if step.model_task_type == "FAST":
            return {"result": f"Fast model response for {step.id}"}
        elif step.model_task_type == "CODING":
            return {"result": f"Coding model response for {step.id}"}
        elif step.model_task_type == "REASONING":
            return {"result": f"Reasoning model response for {step.id}"}
        else:
            return {"result": f"Model response for {step.id}"}
    
    async def _execute_tool_call_step(self, step: ToolCallStep, skill_state: Dict[str, Any], original_inputs: Dict[str, Any]) -> Any:
        """Execute a tool call step."""
        # Resolve inputs - replace placeholders with actual values
        resolved_inputs = {}
        for key, value in step.inputs.items():
            if isinstance(value, str) and value.startswith("{{") and value.endswith("}}"):
                # Handle template variables like {{inputs.param}} or {{step_1.output}}
                template_var = value[2:-2].strip()
                if template_var.startswith("inputs."):
                    param_name = template_var[7:]  # Remove "inputs."
                    resolved_inputs[key] = original_inputs.get(param_name, "")
                elif template_var.startswith("step_"):
                    # Reference to previous step output
                    resolved_inputs[key] = skill_state.get(template_var, "")
                else:
                    resolved_inputs[key] = skill_state.get(template_var, "")
            else:
                resolved_inputs[key] = value
        
        # In a real implementation, we would call the tool executor
        # For now, return a placeholder
        self._log.info("executing_tool_call", step_id=step.id, tool_id=step.tool_id)
        
        # Simulate tool response based on tool type
        if step.tool_id == "web_search":
            return {
                "results": [
                    {
                        "title": f"Search result for {resolved_inputs.get('query', 'unknown')}",
                        "url": "https://example.com",
                        "snippet": f"This is a simulated search result for {resolved_inputs.get('query', 'unknown')}"
                    }
                ]
            }
        elif step.tool_id == "file_read":
            return {"content": f"Content of file {resolved_inputs.get('path', 'unknown')}"}
        elif step.tool_id == "file_write":
            return {"success": True, "message": f"Wrote to {resolved_inputs.get('path', 'unknown')}"}
        else:
            return {"result": f"Tool {step.tool_id} executed"}
    
    async def _execute_skill_call_step(self, step: SkillCallStep, skill_state: Dict[str, Any], original_inputs: Dict[str, Any]) -> Any:
        """Execute a skill call step (nested skill)."""
        # Resolve inputs - replace placeholders with actual values
        resolved_inputs = {}
        for key, value in step.inputs.items():
            if isinstance(value, str) and value.startswith("{{") and value.endswith("}}"):
                # Handle template variables like {{inputs.param}} or {{step_1.output}}
                template_var = value[2:-2].strip()
                if template_var.startswith("inputs."):
                    param_name = template_var[7:]  # Remove "inputs."
                    resolved_inputs[key] = original_inputs.get(param_name, "")
                elif template_var.startswith("step_"):
                    # Reference to previous step output
                    resolved_inputs[key] = skill_state.get(template_var, "")
                else:
                    resolved_inputs[key] = skill_state.get(template_var, "")
            else:
                resolved_inputs[key] = value
        
        # In a real implementation, we would delegate to the skill composer
        # For now, we'll simulate skill execution
        self._log.info("executing_skill_call", step_id=step.id, skill_id=step.skill_id, version=step.skill_version)
        
        # Simulate nested skill response
        return {
            "result": f"Nested skill {step.skill_id} executed",
            "outputs": {"message": f"Completed execution of {step.skill_id}"}
        }
    
    async def cleanup(self) -> None:
        """Clean up invoker resources."""
        self._log.info("skill_invoker_cleaned_up")


class SkillComposer:
    """Resolves nested skill calls."""
    
    def __init__(self, registry: SkillRegistry, skill_invoker: SkillInvoker):
        """Initialize the skill composer.
        
        Args:
            registry: Skill registry for looking up skills
            skill_invoker: Skill invoker for executing skills
        """
        self._registry = registry
        self._skill_invoker = skill_invoker
        self._log = logger.bind(component="skill_composer")
    
    async def resolve(
        self, 
        skill_call_step: SkillCallStep, 
        inputs: Dict[str, Any],
        call_stack: List[str] = None
    ) -> SkillResult:
        """Resolve a nested skill call.
        
        Args:
            skill_call_step: The skill call step to resolve
            inputs: Input values for the skill
            call_stack: Stack of skill calls to detect circular dependencies
            
        Returns:
            Result of executing the nested skill
            
        Raises:
            SkillCircularDependencyError: If circular dependency is detected
        """
        if call_stack is None:
            call_stack = []
        
        # Check for circular dependency
        skill_identifier = f"{skill_call_step.skill}:{skill_call_step.version}"
        if skill_identifier in call_stack:
            from .exceptions import SkillCircularDependencyError
            raise SkillCircularDependencyError(
                f"Circular dependency detected: {' -> '.join(call_stack + [skill_identifier])}"
            )
        
        # Add to call stack
        new_call_stack = call_stack + [skill_identifier]
        
        # Get the skill specification
        spec = await self._registry.get(
            skill_call_step.skill, 
            skill_call_step.version
        )
        
        if spec is None:
            raise ValueError(
                f"Skill not found: {skill_call_step.skill} version {skill_call_step.version}"
            )
        
        # Map inputs according to skill_call_step.inputs
        mapped_inputs: Dict[str, Any] = {}
        for input_key, input_value in skill_call_step.inputs.items():
            if isinstance(input_value, str) and input_value.startswith("{{") and input_value.endswith("}}"):
                # Handle template variables like {{inputs.param}} or {{step_1.output}}
                template_var = input_value[2:-2].strip()
                if template_var.startswith("inputs."):
                    param_name = template_var[7:]  # Remove "inputs."
                    mapped_inputs[input_key] = inputs.get(param_name, "")
                elif template_var.startswith("step_"):
                    # Reference to previous step output - in a real implementation,
                    # this would come from the skill execution state
                    # For now, we'll look in the inputs or return empty
                    mapped_inputs[input_key] = inputs.get(template_var, "")
                else:
                    # Direct reference to inputs or state
                    mapped_inputs[input_key] = inputs.get(template_var, "")
            else:
                mapped_inputs[input_key] = input_value
        
        # Execute the skill using the skill invoker
        result = await self._skill_invoker.execute(spec, mapped_inputs)
        
        return result


class SkillCache:
    """Cache for skill results based on input hash."""
    
    def __init__(self, redis_client: Any):
        """Initialize the skill cache.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client
        self._log = logger.bind(component="skill_cache")
    
    def _compute_input_hash(self, inputs: Dict[str, Any]) -> str:
        """Compute a hash of the skill inputs for caching.
        
        Args:
            inputs: Input parameters
            
        Returns:
            SHA256 hash of the inputs
        """
        import hashlib
        import json
        
        # Create a canonical JSON representation
        canonical = json.dumps(inputs, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode()).hexdigest()[:16]
    
    async def get(
        self, 
        skill_name: str, 
        version: str, 
        inputs: Dict[str, Any]
    ) -> Optional[SkillResult]:
        """Get a cached skill result.
        
        Args:
            skill_name: Name of the skill
            version: Version of the skill
            inputs: Input parameters
            
        Returns:
            Cached result or None if not found
        """
        input_hash = self._compute_input_hash(inputs)
        cache_key = f"skill:{skill_name}:{version}:{input_hash}"
        
        # Try to get from Redis
        cached_data = await self.redis.get(cache_key)
        if cached_data is None:
            return None
        
        # Deserialize the SkillResult
        try:
            import json
            from .base import SkillResult
            
            # Handle both string and bytes responses from Redis
            if isinstance(cached_data, bytes):
                cached_data = cached_data.decode('utf-8')
            
            data = json.loads(cached_data)
            return SkillResult(
                outputs=data.get("outputs", {}),
                steps_taken=data.get("steps_taken", 0),
                cost_usd=data.get("cost_usd", 0.0),
                duration_ms=data.get("duration_ms", 0),
                cached=True,
                skill_id=data.get("skill_id", ""),
                skill_version=data.get("skill_version", "")
            )
        except Exception as e:
            self._log.error("error_deserializing_skill_result", error=str(e))
            return None
    
    async def set(
        self, 
        skill_name: str, 
        version: str, 
        inputs: Dict[str, Any], 
        result: SkillResult,
        ttl: int = 3600
    ) -> None:
        """Cache a skill result.
        
        Args:
            skill_name: Name of the skill
            version: Version of the skill
            inputs: Input parameters
            result: Result to cache
            ttl: Time to live in seconds (default 1 hour)
        """
        input_hash = self._compute_input_hash(inputs)
        cache_key = f"skill:{skill_name}:{version}:{input_hash}"
        
        # Serialize the SkillResult
        try:
            import json
            
            data = {
                "outputs": result.outputs,
                "steps_taken": result.steps_taken,
                "cost_usd": result.cost_usd,
                "duration_ms": result.duration_ms,
                "cached": result.cached,
                "skill_id": result.skill_id,
                "skill_version": result.skill_version
            }
            
            serialized = json.dumps(data)
            
            # Store in Redis with TTL
            await self.redis.set(cache_key, serialized, ex=ttl)
            self._log.debug("skill_cache_set", skill=skill_name, hash=input_hash, ttl=ttl)
        except Exception as e:
            self._log.error("error_serializing_skill_result", error=str(e))


class SkillEvaluator:
    """Evaluates skill output quality."""
    
    def __init__(self):
        """Initialize the skill evaluator."""
        self._log = logger.bind(component="skill_evaluator")
        # In a real implementation, this would use an LLM as judge
        self._judge_model = None
    
    async def score(
        self, 
        skill_name: str, 
        result: SkillResult, 
        expected_schema: Dict[str, Any]
    ) -> float:
        """Score a skill result against an expected schema.
        
        Args:
            skill_name: Name of the skill
            result: Skill execution result
            expected_schema: Expected output schema
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        # In a real implementation, we would:
        # 1. Check if output matches expected schema (0 or 1)
        # 2. Use LLM judge to evaluate completeness and quality (0.0-1.0)
        # 3. Return weighted average
        
        # For now, we implement a simple schema match score (ratio of expected keys present)
        if not isinstance(expected_schema, dict) or not expected_schema:
            # If expected_schema is not a dict or is empty, we cannot perform schema matching
            # Return a default score (could be 0.0 or 1.0, but we return 0.0 to be safe)
            return 0.0
        
        expected_keys = set(expected_schema.keys())
        actual_keys = set(result.outputs.keys())
        
        if not expected_keys:
            # No expected keys, so we consider it a match
            return 1.0
        
        # Calculate the ratio of expected keys that are present in the actual output
        matching_keys = expected_keys & actual_keys
        score = len(matching_keys) / len(expected_keys)
        
        self._log.debug("skill_evaluated", skill=skill_name, score=score)
        return score
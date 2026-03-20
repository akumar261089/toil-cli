"""Identity Engine for AI OS Phase 2.

Manages system identity configuration, loading from YAML files,
and generating system prompt blocks for model integration.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Optional

import structlog
import yaml

from ai_os.models.router import ModelAdapter, GenerationRequest

logger = structlog.get_logger()


class IdentityComponentType(Enum):
    """Types of identity components."""
    CORE = "core"
    CAPABILITY = "capability"
    CONSTRAINT = "constraint"
    PERSONALITY = "personality"


@dataclass(frozen=True)
class IdentityComponent:
    """A single component of system identity.

    Attributes:
        name: Component identifier
        component_type: Type of component
        content: The content/description
        priority: Priority for ordering (higher = more important)
    """
    name: str
    component_type: IdentityComponentType
    content: str
    priority: int = 0

    def __hash__(self) -> int:
        return hash((self.name, self.component_type.value, self.content))


@dataclass(frozen=True)
class SystemIdentity:
    """Complete system identity configuration.

    This is an immutable, frozen dataclass that represents
    the AI system's self-concept and behavioral guidelines.

    Attributes:
        name: System name
        version: System version
        purpose: Core purpose statement
        components: List of identity components
        metadata: Additional metadata
    """
    name: str
    version: str
    purpose: str
    components: tuple[IdentityComponent, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict, hash=False)

    def __hash__(self) -> int:
        return hash((self.name, self.version, self.purpose, self.components))

    def get_components_by_type(
        self,
        component_type: IdentityComponentType
    ) -> list[IdentityComponent]:
        """Get all components of a specific type, sorted by priority."""
        components = [
            c for c in self.components
            if c.component_type == component_type
        ]
        return sorted(components, key=lambda c: -c.priority)

    def generate_system_prompt_block(self) -> str:
        """Generate a system prompt block from identity.

        This method creates a formatted system prompt that can be
        prepended to every model call to establish the AI's identity.

        Returns:
            Formatted system prompt string
        """
        lines = [
            f"# {self.name} v{self.version}",
            "",
            f"## Purpose",
            self.purpose,
            "",
        ]

        # Add components by type
        for comp_type in IdentityComponentType:
            components = self.get_components_by_type(comp_type)
            if components:
                lines.append(f"## {comp_type.value.title()}s")
                for comp in components:
                    lines.append(f"- **{comp.name}**: {comp.content}")
                lines.append("")

        return "\n".join(lines)


class IdentityEngine:
    """Engine for managing system identity.

    Loads identity from configuration files and provides
    integration with the ModelAdapter for automatic prompt injection.

    Attributes:
        identity: The loaded SystemIdentity
        config_path: Path to identity configuration
    """

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize the identity engine.

        Args:
            config_path: Path to identity.yaml. If None, uses default.
        """
        self.config_path = config_path or Path("ai_os/config/identity.yaml")
        self._identity: Optional[SystemIdentity] = None
        self._cache: dict[str, str] = {}

    @property
    def identity(self) -> SystemIdentity:
        """Get the loaded identity, loading if necessary."""
        if self._identity is None:
            self._identity = self._load_identity()
        return self._identity

    def _load_identity(self) -> SystemIdentity:
        """Load identity from YAML configuration.

        Returns:
            SystemIdentity instance

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config is invalid
        """
        if not self.config_path.exists():
            logger.warning(
                "Identity config not found, using defaults",
                path=str(self.config_path)
            )
            return self._create_default_identity()

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not isinstance(data, dict):
                raise ValueError("Identity config must be a dictionary")

            # Parse components
            components = []
            for comp_data in data.get('components', []):
                component = IdentityComponent(
                    name=comp_data['name'],
                    component_type=IdentityComponentType(comp_data['type']),
                    content=comp_data['content'],
                    priority=comp_data.get('priority', 0)
                )
                components.append(component)

            identity = SystemIdentity(
                name=data.get('name', 'AI OS'),
                version=data.get('version', '0.1.0'),
                purpose=data.get('purpose', 'An AI operating system'),
                components=tuple(components),
                metadata=data.get('metadata', {})
            )

            logger.info(
                "Identity loaded successfully",
                name=identity.name,
                version=identity.version,
                component_count=len(components)
            )

            return identity

        except Exception as e:
            logger.error("Failed to load identity config", error=str(e))
            return self._create_default_identity()

    def _create_default_identity(self) -> SystemIdentity:
        """Create default identity when config is missing."""
        return SystemIdentity(
            name="AI OS",
            version="2.0.0",
            purpose=(
                "An autonomous AI operating system that assists users by "
                "understanding goals, planning execution, and utilizing tools safely."
            ),
            components=tuple([
                IdentityComponent(
                    name="Safety First",
                    component_type=IdentityComponentType.CONSTRAINT,
                    content="Always prioritize user safety and data security",
                    priority=100
                ),
                IdentityComponent(
                    name="Tool Usage",
                    component_type=IdentityComponentType.CAPABILITY,
                    content="Execute bash, file, and web tools with proper permissions",
                    priority=50
                ),
                IdentityComponent(
                    name="Transparency",
                    component_type=IdentityComponentType.PERSONALITY,
                    content="Explain reasoning and actions clearly",
                    priority=30
                ),
            ])
        )

    def reload(self) -> SystemIdentity:
        """Reload identity from configuration.

        Returns:
            Updated SystemIdentity
        """
        self._identity = None
        self._cache.clear()
        return self.identity

    def get_system_prompt(self) -> str:
        """Get the system prompt block.

        Returns:
            Formatted system prompt from identity
        """
        cache_key = "system_prompt"
        if cache_key not in self._cache:
            self._cache[cache_key] = self.identity.generate_system_prompt_block()
        return self._cache[cache_key]

    def inject_into_request(
        self,
        request: GenerationRequest,
        prepend: bool = True
    ) -> GenerationRequest:
        """Inject identity into a generation request.

        Modifies the request to include the system identity prompt.

        Args:
            request: Original generation request
            prepend: Whether to prepend or append identity

        Returns:
            Modified request with identity injected
        """
        identity_prompt = self.get_system_prompt()

        if prepend:
            new_system = identity_prompt
            if request.system_prompt:
                new_system = f"{identity_prompt}\n\n{request.system_prompt}"
        else:
            new_system = request.system_prompt or ""
            new_system = f"{new_system}\n\n{identity_prompt}"

        return GenerationRequest(
            messages=request.messages,
            system_prompt=new_system,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            stream=request.stream
        )

    async def generate_with_identity(
        self,
        adapter: ModelAdapter,
        request: GenerationRequest
    ) -> Any:
        """Generate text with identity automatically injected.

        This is a convenience method that injects the system identity
        into the request before calling the model adapter.

        Args:
            adapter: Model adapter to use
            request: Generation request

        Returns:
            GenerationResponse from the adapter
        """
        modified_request = self.inject_into_request(request)
        return await adapter.generate(modified_request)

    def get_identity_summary(self) -> dict[str, Any]:
        """Get a summary of the current identity.

        Returns:
            Dictionary with identity summary
        """
        identity = self.identity
        return {
            "name": identity.name,
            "version": identity.version,
            "purpose": identity.purpose,
            "component_count": len(identity.components),
            "components_by_type": {
                t.value: len(identity.get_components_by_type(t))
                for t in IdentityComponentType
            },
            "metadata": identity.metadata
        }

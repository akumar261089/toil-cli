"""Unit tests for Identity Engine."""

import pytest
from pathlib import Path
from dataclasses import asdict

from ai_os.cognitive.identity_engine import (
    IdentityEngine,
    SystemIdentity,
    IdentityComponent,
    IdentityComponentType
)
from ai_os.models.router import GenerationRequest


class TestIdentityComponent:
    """Tests for IdentityComponent."""

    def test_component_creation(self):
        """Test creating an identity component."""
        component = IdentityComponent(
            name="Test Component",
            component_type=IdentityComponentType.CORE,
            content="Test content",
            priority=50
        )

        assert component.name == "Test Component"
        assert component.component_type == IdentityComponentType.CORE
        assert component.content == "Test content"
        assert component.priority == 50

    def test_component_hash(self):
        """Test component hashing."""
        c1 = IdentityComponent("Test", IdentityComponentType.CORE, "Content", 50)
        c2 = IdentityComponent("Test", IdentityComponentType.CORE, "Content", 50)
        c3 = IdentityComponent("Other", IdentityComponentType.CORE, "Content", 50)

        assert hash(c1) == hash(c2)
        assert hash(c1) != hash(c3)


class TestSystemIdentity:
    """Tests for SystemIdentity."""

    def test_identity_creation(self):
        """Test creating system identity."""
        identity = SystemIdentity(
            name="Test AI",
            version="1.0.0",
            purpose="Testing",
            components=tuple([
                IdentityComponent("Safety", IdentityComponentType.CONSTRAINT, "Be safe", 100),
                IdentityComponent("Capability", IdentityComponentType.CAPABILITY, "Do things", 50)
            ])
        )

        assert identity.name == "Test AI"
        assert identity.version == "1.0.0"
        assert identity.purpose == "Testing"
        assert len(identity.components) == 2

    def test_get_components_by_type(self):
        """Test filtering components by type."""
        identity = SystemIdentity(
            name="Test",
            version="1.0.0",
            purpose="Test",
            components=tuple([
                IdentityComponent("C1", IdentityComponentType.CORE, "Content", 50),
                IdentityComponent("C2", IdentityComponentType.CORE, "Content", 100),
                IdentityComponent("C3", IdentityComponentType.CONSTRAINT, "Content", 75)
            ])
        )

        core_components = identity.get_components_by_type(IdentityComponentType.CORE)
        assert len(core_components) == 2
        assert core_components[0].priority == 100  # Sorted by priority descending

    def test_generate_system_prompt_block(self):
        """Test system prompt generation."""
        identity = SystemIdentity(
            name="Test AI",
            version="1.0.0",
            purpose="A test AI system",
            components=tuple([
                IdentityComponent("Safety", IdentityComponentType.CONSTRAINT, "Always be safe", 100)
            ])
        )

        prompt = identity.generate_system_prompt_block()

        assert "Test AI v1.0.0" in prompt
        assert "A test AI system" in prompt
        assert "Safety" in prompt
        assert "Always be safe" in prompt


class TestIdentityEngine:
    """Tests for IdentityEngine."""

    def test_default_identity(self):
        """Test loading default identity."""
        engine = IdentityEngine(config_path=Path("/nonexistent/path.yaml"))

        identity = engine.identity
        assert identity.name == "AI OS"
        assert identity.version == "2.0.0"
        assert len(identity.components) > 0

    def test_get_system_prompt(self):
        """Test getting system prompt."""
        engine = IdentityEngine(config_path=Path("/nonexistent/path.yaml"))

        prompt = engine.get_system_prompt()
        assert "AI OS" in prompt
        assert "Purpose" in prompt

    def test_inject_into_request(self):
        """Test injecting identity into request."""
        engine = IdentityEngine(config_path=Path("/nonexistent/path.yaml"))

        request = GenerationRequest(
            messages=[{"role": "user", "content": "Hello"}],
            system_prompt="Original system prompt"
        )

        modified = engine.inject_into_request(request)

        assert "AI OS" in modified.system_prompt
        assert "Original system prompt" in modified.system_prompt
        assert modified.messages == request.messages

    def test_get_identity_summary(self):
        """Test getting identity summary."""
        engine = IdentityEngine(config_path=Path("/nonexistent/path.yaml"))

        summary = engine.get_identity_summary()

        assert "name" in summary
        assert "version" in summary
        assert "component_count" in summary
        assert "components_by_type" in summary

    def test_reload(self):
        """Test reloading identity."""
        engine = IdentityEngine(config_path=Path("/nonexistent/path.yaml"))

        # Get initial identity
        identity1 = engine.identity

        # Reload
        identity2 = engine.reload()

        assert identity1.name == identity2.name


class TestIdentityIntegration:
    """Integration tests for identity system."""

    def test_identity_in_every_request(self, tmp_path):
        """AC1: Identity block appears in every model call."""
        # Create a test identity file
        config_file = tmp_path / "identity.yaml"
        config_file.write_text("""
name: "Test System"
version: "1.0.0"
purpose: "Testing identity injection"
components:
  - name: "Test Component"
    type: "core"
    content: "This is a test"
    priority: 100
""")

        engine = IdentityEngine(config_path=config_file)

        # Create a request
        request = GenerationRequest(
            messages=[{"role": "user", "content": "Test"}],
            system_prompt=""
        )

        # Inject identity
        modified = engine.inject_into_request(request)

        # Verify identity is present
        assert "Test System" in modified.system_prompt
        assert "Test Component" in modified.system_prompt
        assert "This is a test" in modified.system_prompt

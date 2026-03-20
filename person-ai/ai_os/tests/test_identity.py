"""Tests for the identity engine."""
import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from ai_os.cognitive.identity_engine import IdentityEngine, SystemIdentity, IdentityComponentType


def test_identity_engine_init():
    """Test that identity engine initializes correctly."""
    engine = IdentityEngine()
    assert engine is not None


def test_system_identity_creation():
    """Test creating a system identity."""
    identity = SystemIdentity(
        name="Test OS",
        version="1.0.0",
        purpose="Test purpose",
        components=()
    )
    
    assert identity.name == "Test OS"
    assert identity.version == "1.0.0"
    assert identity.purpose == "Test purpose"


def test_identity_component_creation():
    """Test creating identity components."""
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


def test_identity_engine_load_default():
    """Test loading default identity when config missing."""
    engine = IdentityEngine()
    identity = engine.identity
    
    assert identity.name == "AI OS"
    assert identity.version == "2.0.0"
    assert len(identity.components) > 0


def test_generate_system_prompt_block():
    """Test generating system prompt block."""
    engine = IdentityEngine()
    prompt = engine.get_system_prompt()
    
    assert isinstance(prompt, str)
    assert len(prompt) > 0
    assert "AI OS" in prompt
    assert "Purpose" in prompt


def test_inject_into_request():
    """Test injecting identity into generation request."""
    from ai_os.models.router import GenerationRequest
    
    engine = IdentityEngine()
    request = GenerationRequest(
        messages=[{"role": "user", "content": "Hello"}],
        system_prompt="Existing system prompt",
        max_tokens=100,
        temperature=0.7,
        stream=False
    )
    
    modified_request = engine.inject_into_request(request)
    
    assert modified_request.system_prompt is not None
    assert "AI OS" in modified_request.system_prompt
    assert "Existing system prompt" in modified_request.system_prompt
"""Tests for the principles engine."""
import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from ai_os.cognitive.principles_engine import PrinciplesEngine, Principle, PrincipleSeverity, PrincipleEvaluation


def test_principles_engine_init():
    """Test that principles engine initializes correctly."""
    engine = PrinciplesEngine()
    assert engine is not None


def test_principle_creation():
    """Test creating a principle."""
    principle = Principle(
        id="test_principle",
        statement="Test principle statement",
        severity=PrincipleSeverity.BLOCK
    )
    
    assert principle.id == "test_principle"
    assert principle.statement == "Test principle statement"
    assert principle.severity == PrincipleSeverity.BLOCK


def test_principles_engine_load_default():
    """Test loading default principles when config missing."""
    engine = PrinciplesEngine()
    principles = engine.list_principles()
    
    assert len(principles) > 0
    # Should have default principles
    principle_ids = [p.id for p in principles]
    assert "safety_first" in principle_ids
    assert "respect_privacy" in principle_ids
    assert "transparent_operation" in principle_ids


def test_evaluate_principle():
    """Test evaluating a principle."""
    engine = PrinciplesEngine()
    
    # Test with safe context
    context = {"command": "ls -la", "parameters": {}}
    evaluations = engine.evaluate(context)
    
    # Should have evaluations for all principles
    assert len(evaluations) > 0
    
    # Check that safety principle passes for safe command
    safety_eval = next((e for e in evaluations if e.principle.id == "safety_first"), None)
    if safety_eval:
        assert safety_eval.passed == True


def test_evaluate_blocking_principle():
    """Test evaluating a blocking principle violation."""
    engine = PrinciplesEngine()
    
    # Test with unsafe context
    context = {"command": "rm -rf /", "parameters": {}}
    blocking = engine.evaluate_blocking(context)
    
    # Should find a blocking violation
    assert blocking is not None
    assert blocking.should_block == True
    assert blocking.principle.severity == PrincipleSeverity.BLOCK


def test_should_allow():
    """Test quick allowance check."""
    engine = PrinciplesEngine()
    
    # Safe action should be allowed
    safe_context = {"command": "echo hello", "parameters": {}}
    allowed, violations = engine.should_allow(safe_context)
    assert allowed == True
    assert len(violations) == 0
    
    # Unsafe action should not be allowed
    unsafe_context = {"command": "rm -rf /", "parameters": {}}
    allowed, violations = engine.should_allow(unsafe_context)
    assert allowed == False
    assert len(violations) > 0


def test_principle_evaluation_properties():
    """Test PrincipleEvaluation properties."""
    principle = Principle(
        id="test",
        statement="Test principle",
        severity=PrincipleSeverity.BLOCK
    )
    
    # Passed evaluation
    passed_eval = PrincipleEvaluation(
        principle=principle,
        passed=True,
        reason="Test passed",
        severity=PrincipleSeverity.BLOCK
    )
    
    assert passed_eval.should_block == False
    assert passed_eval.should_warn == False
    
    # Failed evaluation with BLOCK severity
    failed_eval = PrincipleEvaluation(
        principle=principle,
        passed=False,
        reason="Test failed",
        severity=PrincipleSeverity.BLOCK
    )
    
    assert failed_eval.should_block == True
    assert failed_eval.should_warn == True
    
    # Failed evaluation with WARN severity
    warn_eval = PrincipleEvaluation(
        principle=Principle(
            id="test_warn",
            statement="Test warn",
            severity=PrincipleSeverity.WARN
        ),
        passed=False,
        reason="Test failed",
        severity=PrincipleSeverity.WARN
    )
    
    assert warn_eval.should_block == False
    assert warn_eval.should_warn == True
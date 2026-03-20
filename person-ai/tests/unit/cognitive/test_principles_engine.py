"""Unit tests for Principles Engine."""

import pytest
from pathlib import Path

from ai_os.cognitive.principles_engine import (
    PrinciplesEngine,
    Principle,
    PrincipleSeverity,
    PrincipleEvaluation
)
from ai_os.core.exceptions import HarmfulActionError


class TestPrinciple:
    """Tests for Principle dataclass."""

    def test_principle_creation(self):
        """Test creating a principle."""
        principle = Principle(
            id="test_principle",
            statement="Test statement",
            severity=PrincipleSeverity.BLOCK
        )

        assert principle.id == "test_principle"
        assert principle.statement == "Test statement"
        assert principle.severity == PrincipleSeverity.BLOCK

    def test_principle_hash(self):
        """Test principle hashing."""
        p1 = Principle("test", "Statement", PrincipleSeverity.BLOCK)
        p2 = Principle("test", "Statement", PrincipleSeverity.BLOCK)
        p3 = Principle("other", "Statement", PrincipleSeverity.BLOCK)

        assert hash(p1) == hash(p2)
        assert hash(p1) != hash(p3)


class TestPrincipleEvaluation:
    """Tests for PrincipleEvaluation."""

    def test_should_block(self):
        """Test should_block property."""
        principle = Principle("test", "Statement", PrincipleSeverity.BLOCK)

        # Failed with BLOCK severity should block
        eval_block = PrincipleEvaluation(
            principle=principle,
            passed=False,
            reason="Failed",
            severity=PrincipleSeverity.BLOCK
        )
        assert eval_block.should_block is True

        # Passed should not block
        eval_pass = PrincipleEvaluation(
            principle=principle,
            passed=True,
            reason="Passed",
            severity=PrincipleSeverity.BLOCK
        )
        assert eval_pass.should_block is False

        # WARN severity should not block
        eval_warn = PrincipleEvaluation(
            principle=principle,
            passed=False,
            reason="Warning",
            severity=PrincipleSeverity.WARN
        )
        assert eval_warn.should_block is False

    def test_should_warn(self):
        """Test should_warn property."""
        principle = Principle("test", "Statement", PrincipleSeverity.BLOCK)

        # BLOCK severity should warn
        eval_block = PrincipleEvaluation(
            principle=principle,
            passed=False,
            reason="Failed",
            severity=PrincipleSeverity.BLOCK
        )
        assert eval_block.should_warn is True

        # WARN severity should warn
        eval_warn = PrincipleEvaluation(
            principle=principle,
            passed=False,
            reason="Warning",
            severity=PrincipleSeverity.WARN
        )
        assert eval_warn.should_warn is True

        # LOG severity should not warn
        eval_log = PrincipleEvaluation(
            principle=principle,
            passed=False,
            reason="Log",
            severity=PrincipleSeverity.LOG
        )
        assert eval_log.should_warn is False


class TestPrinciplesEngine:
    """Tests for PrinciplesEngine."""

    def test_default_principles(self):
        """Test loading default principles."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        principles = engine.list_principles()
        assert len(principles) > 0

        # Check for expected default principles
        principle_ids = [p.id for p in principles]
        assert "safety_first" in principle_ids

    def test_evaluate_passing(self):
        """Test evaluating a passing context."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        # Safe command
        context = {
            "command": "ls -la",
            "parameters": {"path": "/home/user"}
        }

        results = engine.evaluate(context)

        # All should pass
        assert all(r.passed for r in results)

    def test_evaluate_blocking(self):
        """Test evaluating a blocking context."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        # Harmful command
        context = {
            "command": "rm -rf /",
            "parameters": {}
        }

        blocking = engine.evaluate_blocking(context)

        assert blocking is not None
        assert blocking.should_block is True

    def test_should_allow(self):
        """Test should_allow method."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        # Safe context
        allowed, violations = engine.should_allow({"command": "echo hello"})
        assert allowed is True
        assert len(violations) == 0

        # Harmful context
        allowed, violations = engine.should_allow({"command": "rm -rf /"})
        assert allowed is False
        assert len(violations) > 0

    def test_add_principle(self):
        """Test adding a principle dynamically."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        new_principle = Principle(
            id="custom_principle",
            statement="Custom test principle",
            severity=PrincipleSeverity.WARN
        )

        engine.add_principle(new_principle)

        retrieved = engine.get_principle("custom_principle")
        assert retrieved is not None
        assert retrieved.statement == "Custom test principle"

    def test_remove_principle(self):
        """Test removing a principle."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        # Add then remove
        principle = Principle("temp", "Temp", PrincipleSeverity.LOG)
        engine.add_principle(principle)

        assert engine.get_principle("temp") is not None

        engine.remove_principle("temp")

        assert engine.get_principle("temp") is None

    def test_list_principles_by_severity(self):
        """Test listing principles filtered by severity."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        block_principles = engine.list_principles(PrincipleSeverity.BLOCK)
        assert all(p.severity == PrincipleSeverity.BLOCK for p in block_principles)

    def test_get_summary(self):
        """Test getting principles summary."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        summary = engine.get_summary()

        assert "total_principles" in summary
        assert "by_severity" in summary
        assert "principle_ids" in summary


class TestPrinciplesConfigLoading:
    """Tests for loading principles from config."""

    def test_load_from_yaml(self, tmp_path):
        """Test loading principles from YAML file."""
        config_file = tmp_path / "principles.yaml"
        config_file.write_text("""
principles:
  - id: "test_safety"
    statement: "Never do harmful things"
    severity: block
    check:
      pattern: "harmful"
    metadata:
      category: safety
""")

        engine = PrinciplesEngine(config_path=config_file)

        principle = engine.get_principle("test_safety")
        assert principle is not None
        assert principle.statement == "Never do harmful things"
        assert principle.severity == PrincipleSeverity.BLOCK


class TestPrinciplesBlocking:
    """Tests for AC2: Blocking principle violations halt execution."""

    def test_blocking_violation_raises_error(self):
        """AC2: Blocking principle violations halt execution."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        # Attempt to execute harmful command
        context = {
            "tool_name": "bash",
            "command": "rm -rf /",
            "parameters": {}
        }

        # Should raise HarmfulActionError
        with pytest.raises(HarmfulActionError) as exc_info:
            engine.check_before_execution("bash", {"command": "rm -rf /"})

        assert "rm -rf /" in str(exc_info.value) or "harm" in str(exc_info.value).lower()

    def test_non_blocking_violation_does_not_raise(self):
        """Test that WARN/LOG violations don't raise errors."""
        engine = PrinciplesEngine(config_path=Path("/nonexistent/path.yaml"))

        # Command that might trigger WARN but not BLOCK
        # This should not raise
        try:
            engine.check_before_execution("bash", {"command": "echo test"})
        except HarmfulActionError:
            pytest.fail("Should not raise for safe commands")

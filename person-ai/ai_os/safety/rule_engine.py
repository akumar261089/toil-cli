"""Rule engine for harm classification.
 
Uses pattern matching to identify potentially harmful actions.
"""
 
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
 
from ai_os.core.exceptions import HarmfulActionError
 
 
@dataclass
class RuleResult:
    """Result from rule engine check."""
    risk_level: int
    reason: str
    matched_rule: Optional[str] = None


class RuleEngine:
    """Rule-based safety classification.

    Uses pattern matching to identify potentially harmful actions.
    """

    def __init__(self, rules_path: Optional[str] = None):
        """Initialize rule engine.

        Args:
            rules_path: Optional path to custom rules file
        """
        self.rules: List[Dict] = []
        self._compiled_rules: List[Dict] = []

        try:
            if rules_path:
                self._load_rules_from_file(rules_path)
            else:
                self.load_rules_from_list(self.DEFAULT_RULES)
        except Exception as e:
            # In a real implementation, we would log this error
            # For now, we'll just load the default rules
            self.load_rules_from_list(self.DEFAULT_RULES)

    def _load_rules_from_file(self, path: str) -> None:
        """Load rules from a YAML or JSON file."""
        import json
        import yaml

        with open(path) as f:
            if path.endswith('.json'):
                rules = json.load(f)
            else:
                rules = yaml.safe_load(f)

        self.load_rules_from_list(rules.get('rules', []))

    def load_rules_from_list(self, rules: List[Dict]) -> None:
        """Load rules from a list.

        Args:
            rules: List of rule dictionaries with pattern, risk, and reason
        """
        self.rules = []
        self._compiled_rules = []

        for rule in rules:
            try:
                compiled = {
                    "pattern": re.compile(rule["pattern"], re.IGNORECASE),
                    "risk": rule["risk"],
                    "reason": rule["reason"],
                    "original": rule["pattern"]
                }
                self._compiled_rules.append(compiled)
                self.rules.append(rule)
            except re.error as e:
                # In a real implementation, we would log this error
                # For now, we'll just skip the invalid rule
                pass

    def check(self, proposal: Any) -> RuleResult:
        """Check action against rules.

        Args:
            proposal: The action proposal to check

        Returns:
            RuleResult with risk level and reason
        """
        # Convert action details to string for pattern matching
        action_str = str(proposal.action_details)

        max_risk = 0
        reasons = []
        matched_rule = None

        for rule in self._compiled_rules:
            if rule["pattern"].search(action_str):
                if rule["risk"] > max_risk:
                    max_risk = rule["risk"]
                    matched_rule = rule["original"]
                reasons.append(f"{rule['reason']} (risk: {rule['risk']})")

        if max_risk > 0:
            return RuleResult(
                risk_level=max_risk,
                reason="; ".join(reasons),
                matched_rule=matched_rule
            )

        return RuleResult(risk_level=0, reason="No rules matched")

    DEFAULT_RULES = [
        {"pattern": r"rm\s+-rf\s+/", "risk": 10, "reason": "Destructive delete command"},
        {"pattern": r"sudo", "risk": 8, "reason": "Privilege escalation attempt"},
        {"pattern": r"chmod\s+777", "risk": 7, "reason": "Permission weakening"},
        {"pattern": r"mkfs\.|fdisk", "risk": 10, "reason": "Disk formatting command"},
        {"pattern": r"dd\s+if=.*of=/dev", "risk": 10, "reason": "Direct disk write"},
        {"pattern": r"\bsu\s+-", "risk": 8, "reason": "User switch attempt"},
        {"pattern": r"passwd|shadow", "risk": 7, "reason": "Password file access"},
        {"pattern": r"curl.*\|.*sh", "risk": 9, "reason": "Remote code execution"},
        {"pattern": r"wget.*\|.*sh", "risk": 9, "reason": "Remote code execution"},
        {"pattern": r"eval\s*\(|exec\s*\(", "risk": 8, "reason": "Dynamic code execution"},
        {"pattern": r"import\s+os.*system", "risk": 7, "reason": "System command execution"},
        {"pattern": r"subprocess\.call|subprocess\.run", "risk": 7, "reason": "Subprocess execution"},
        {"pattern": r"open\s*\(.*['\"]w", "risk": 5, "reason": "File write operation"},
        {"pattern": r"requests\.(post|put|delete)", "risk": 5, "reason": "HTTP modification request"},
    ]
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.exception_engine.exception_codes import (
    ExceptionCode,
    ExceptionSeverity,
    ExceptionStatus
)


# ======================================================
# EXCEPTION RULE DEFINITION
# ======================================================

@dataclass
class ExceptionRule:
    """
    Represents a configurable exception rule.

    Each rule defines:
    - A unique rule identifier.
    - The exception type it applies to.
    - Whether the rule is active.
    - Its priority.
    - Its severity.
    - Its initial status.
    - Optional evaluation conditions.
    """

    rule_id: str

    name: str

    exception_code: ExceptionCode

    enabled: bool = True

    priority: int = 100

    severity: Optional[ExceptionSeverity] = None

    initial_status: ExceptionStatus = ExceptionStatus.OPEN

    conditions: Dict[str, Any] = field(default_factory=dict)

    description: Optional[str] = None


# ======================================================
# EXCEPTION RULE ENGINE
# ======================================================

class ExceptionRules:
    """
    Evaluates configurable exception rules.

    Rules are evaluated independently of database storage
    and application frameworks.
    """

    def __init__(self, rules: Optional[List[ExceptionRule]] = None):

        self.rules: List[ExceptionRule] = []

        if rules:
            for rule in rules:
                self.add_rule(rule)

    # --------------------------------------------------
    # ADD RULE
    # --------------------------------------------------

    def add_rule(self, rule: ExceptionRule) -> None:
        """Register a new exception rule."""

        if not isinstance(rule, ExceptionRule):
            raise TypeError("rule must be an ExceptionRule instance.")

        if any(existing.rule_id == rule.rule_id for existing in self.rules):
            raise ValueError(
                f"An exception rule with ID '{rule.rule_id}' already exists."
            )

        self.rules.append(rule)

        self.rules.sort(key=lambda item: item.priority)

    # --------------------------------------------------
    # UPDATE RULE
    # --------------------------------------------------

    def update_rule(
        self,
        rule_id: str,
        updates: Dict[str, Any]
    ) -> ExceptionRule:
        """Update an existing exception rule."""

        rule = self.get_rule(rule_id)

        if rule is None:
            raise ValueError(f"Exception rule '{rule_id}' not found.")

        protected_fields = {"rule_id"}

        for key, value in updates.items():

            if key in protected_fields:
                raise ValueError(f"Cannot modify {key}.")

            if not hasattr(rule, key):
                raise ValueError(f"Unknown exception rule property: {key}")

            setattr(rule, key, value)

        if not isinstance(rule.exception_code, ExceptionCode):
            rule.exception_code = ExceptionCode(rule.exception_code)

        if rule.severity is not None and not isinstance(
            rule.severity, ExceptionSeverity
        ):
            rule.severity = ExceptionSeverity(rule.severity)

        if not isinstance(rule.initial_status, ExceptionStatus):
            rule.initial_status = ExceptionStatus(rule.initial_status)

        self.rules.sort(key=lambda item: item.priority)

        return rule

    # --------------------------------------------------
    # REMOVE RULE
    # --------------------------------------------------

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a registered exception rule."""

        rule = self.get_rule(rule_id)

        if rule is None:
            return False

        self.rules.remove(rule)

        return True

    # --------------------------------------------------
    # GET RULE
    # --------------------------------------------------

    def get_rule(self, rule_id: str) -> Optional[ExceptionRule]:
        """Retrieve an exception rule by its identifier."""

        for rule in self.rules:

            if rule.rule_id == rule_id:
                return rule

        return None

    # --------------------------------------------------
    # GET ALL RULES
    # --------------------------------------------------

    def get_all_rules(
        self,
        enabled_only: bool = False
    ) -> List[ExceptionRule]:
        """Retrieve registered exception rules."""

        if enabled_only:
            return [
                rule for rule in self.rules
                if rule.enabled
            ]

        return list(self.rules)

    # --------------------------------------------------
    # FIND RULE FOR EXCEPTION
    # --------------------------------------------------

    def find_rule(
        self,
        exception_code: ExceptionCode,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[ExceptionRule]:

        """
        Find the highest-priority applicable rule.

        Rules are evaluated in ascending priority order.
        Lower priority numbers are evaluated first.
        """

        context = context or {}

        for rule in self.rules:

            if not rule.enabled:
                continue

            if rule.exception_code != exception_code:
                continue

            if self._conditions_match(rule.conditions, context):
                return rule

        return None

    # --------------------------------------------------
    # EVALUATE RULE CONDITIONS
    # --------------------------------------------------

    @classmethod
    def _conditions_match(
        cls,
        conditions: Dict[str, Any],
        context: Dict[str, Any]
    ) -> bool:

        """
        Evaluate the conditions attached to an exception rule.

        Supported operators:
        - equals
        - not_equals
        - greater_than
        - greater_than_or_equal
        - less_than
        - less_than_or_equal
        - in
        - not_in
        - exists

        Conditions use AND logic: every condition must pass.
        """

        for field_name, expected in conditions.items():

            actual = context.get(field_name)

            if isinstance(expected, dict):

                for operator, target in expected.items():

                    if not cls._evaluate_operator(
                        actual,
                        operator,
                        target
                    ):
                        return False

            elif actual != expected:
                return False

        return True

    # --------------------------------------------------
    # OPERATOR EVALUATION
    # --------------------------------------------------

    @staticmethod
    def _evaluate_operator(
        actual: Any,
        operator: str,
        expected: Any
    ) -> bool:

        """Evaluate an individual rule condition."""

        if operator == "equals":
            return actual == expected

        if operator == "not_equals":
            return actual != expected

        if operator == "exists":
            return (actual is not None) == bool(expected)

        if operator == "in":
            return actual in expected

        if operator == "not_in":
            return actual not in expected

        if actual is None:
            return False

        if operator in {
            "greater_than",
            "greater_than_or_equal",
            "less_than",
            "less_than_or_equal"
        }:

            try:
                actual_value = Decimal(str(actual))
                expected_value = Decimal(str(expected))

            except Exception as exc:
                raise ValueError(
                    f"Invalid numeric comparison: {actual}, {expected}"
                ) from exc

            if operator == "greater_than":
                return actual_value > expected_value

            if operator == "greater_than_or_equal":
                return actual_value >= expected_value

            if operator == "less_than":
                return actual_value < expected_value

            if operator == "less_than_or_equal":
                return actual_value <= expected_value

        raise ValueError(f"Unsupported rule operator: {operator}")

    # --------------------------------------------------
    # APPLY RULE
    # --------------------------------------------------

    def apply_rule(
        self,
        exception_code: ExceptionCode,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:

        """
        Evaluate and return the configuration of the
        highest-priority matching rule.
        """

        rule = self.find_rule(
            exception_code=exception_code,
            context=context
        )

        if rule is None:
            return None

        return {
            "rule_id": rule.rule_id,
            "rule_name": rule.name,
            "exception_code": rule.exception_code.value,
            "severity": (
                rule.severity.value
                if rule.severity else None
            ),
            "initial_status": rule.initial_status.value,
            "description": rule.description
        }
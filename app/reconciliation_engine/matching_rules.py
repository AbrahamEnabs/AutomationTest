from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional


class MatchingRuleError(Exception):
    """Raised when matching rule configuration is invalid."""


@dataclass
class MatchingRule:
    """
    Defines a configurable transaction matching rule.
    """

    rule_id: str
    name: str

    matching_fields: List[str] = field(
        default_factory=lambda: [
            "reference",
            "amount",
            "currency",
        ]
    )

    field_mappings: Dict[str, str] = field(
        default_factory=dict
    )

    priority: int = 100

    enabled: bool = True

    strategy: str = "COMPOSITE"

    amount_tolerance: Decimal = Decimal("0.00")

    date_tolerance_days: int = 0

    confidence_threshold: float = 100.0

    allow_partial_matching: bool = False

    allow_fuzzy_matching: bool = False

    case_sensitive: bool = False

    trim_whitespace: bool = True

    conditions: Dict[str, Any] = field(
        default_factory=dict
    )

    description: Optional[str] = None

    def __post_init__(self):

        if not self.rule_id:
            raise MatchingRuleError(
                "Matching rule ID is required."
            )

        if not self.name:
            raise MatchingRuleError(
                "Matching rule name is required."
            )

        if self.priority < 0:
            raise MatchingRuleError(
                "Rule priority cannot be negative."
            )

        if not 0 <= self.confidence_threshold <= 100:
            raise MatchingRuleError(
                "Confidence threshold must be between 0 and 100."
            )

        try:
            self.amount_tolerance = Decimal(
                str(self.amount_tolerance)
            )
        except Exception as exc:
            raise MatchingRuleError(
                "Invalid amount tolerance."
            ) from exc

        if not self.amount_tolerance.is_finite():
            raise MatchingRuleError(
                "Amount tolerance must be finite."
            )

        if self.amount_tolerance < 0:
            raise MatchingRuleError(
                "Amount tolerance cannot be negative."
            )

        if self.date_tolerance_days < 0:
            raise MatchingRuleError(
                "Date tolerance cannot be negative."
            )

        if not self.matching_fields:
            raise MatchingRuleError(
                "At least one matching field is required."
            )

    # ---------------------------------------------------------
    # FIELD MAPPING
    # ---------------------------------------------------------

    def get_source_field(
        self,
        standard_field: str,
        source: str,
    ) -> str:

        source_mapping = self.field_mappings.get(
            source,
            {},
        )

        return source_mapping.get(
            standard_field,
            standard_field,
        )

    # ---------------------------------------------------------
    # RULE VALIDATION
    # ---------------------------------------------------------

    def validate(self):

        supported_strategies = {
            "REFERENCE",
            "AMOUNT_CURRENCY",
            "COMPOSITE",
            "EXACT",
            "FUZZY",
        }

        if self.strategy.upper() not in supported_strategies:
            raise MatchingRuleError(
                f"Unsupported strategy: {self.strategy}"
            )

        if not self.matching_fields:
            raise MatchingRuleError(
                "Matching fields cannot be empty."
            )

        return True

    # ---------------------------------------------------------
    # SERIALISATION
    # ---------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:

        return {
            "rule_id": self.rule_id,
            "name": self.name,
            "matching_fields": self.matching_fields,
            "field_mappings": self.field_mappings,
            "priority": self.priority,
            "enabled": self.enabled,
            "strategy": self.strategy,
            "amount_tolerance": str(self.amount_tolerance),
            "date_tolerance_days": self.date_tolerance_days,
            "confidence_threshold": self.confidence_threshold,
            "allow_partial_matching": self.allow_partial_matching,
            "allow_fuzzy_matching": self.allow_fuzzy_matching,
            "case_sensitive": self.case_sensitive,
            "trim_whitespace": self.trim_whitespace,
            "conditions": self.conditions,
            "description": self.description,
        }


class MatchingRules:
    """
    Manages multiple matching rules.

    Rules are evaluated in priority order.
    Lower priority numbers execute first.
    """

    def __init__(
        self,
        rules: Optional[List[MatchingRule]] = None,
    ):

        self._rules: Dict[str, MatchingRule] = {}

        for rule in rules or []:
            self.add_rule(rule)

    def add_rule(self, rule: MatchingRule):

        if not isinstance(rule, MatchingRule):
            raise MatchingRuleError(
                "Expected a MatchingRule instance."
            )

        rule.validate()

        if rule.rule_id in self._rules:
            raise MatchingRuleError(
                f"Rule already exists: {rule.rule_id}"
            )

        self._rules[rule.rule_id] = rule

    def update_rule(
        self,
        rule_id: str,
        **updates,
    ):

        if rule_id not in self._rules:
            raise MatchingRuleError(
                f"Matching rule not found: {rule_id}"
            )

        current = self._rules[rule_id]

        values = current.to_dict()
        values.update(updates)

        updated = MatchingRule(**values)
        updated.validate()

        self._rules[rule_id] = updated

        return updated

    def remove_rule(self, rule_id: str):

        if rule_id not in self._rules:
            raise MatchingRuleError(
                f"Matching rule not found: {rule_id}"
            )

        return self._rules.pop(rule_id)

    def get_rule(self, rule_id: str):

        return self._rules.get(rule_id)

    def get_all_rules(
        self,
        enabled_only: bool = False,
    ) -> List[MatchingRule]:

        rules = list(self._rules.values())

        if enabled_only:
            rules = [
                rule for rule in rules
                if rule.enabled
            ]

        return sorted(
            rules,
            key=lambda rule: (
                rule.priority,
                rule.rule_id,
            ),
        )

    def get_active_rules(self) -> List[MatchingRule]:

        return self.get_all_rules(enabled_only=True)

    def has_rules(self) -> bool:

        return bool(self._rules)

    def clear(self):

        self._rules.clear()
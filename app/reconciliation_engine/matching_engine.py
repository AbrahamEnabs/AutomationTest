from decimal import Decimal
from typing import Any, Dict, List, Optional, Set

from app.reconciliation_engine.candidate_matcher import (
    CandidateMatcher,
)

from app.reconciliation_engine.matching_rules import (
    MatchingRule,
    MatchingRules,
)

from app.reconciliation_engine.matching_strategies import (
    MatchingStrategyFactory,
)


class MatchingEngineError(Exception):
    """Raised when the matching engine encounters an error."""


class MatchingEngine:
    """
    Coordinates transaction matching.

    Responsibilities:
    - Build candidate indexes.
    - Evaluate configured matching rules.
    - Apply matching strategies.
    - Prevent multiple assignments.
    - Identify ambiguous candidate matches.
    """

    def __init__(
        self,
        matching_rules: Optional[MatchingRules] = None,
        candidate_limit: int = 100,
    ):

        if candidate_limit <= 0:
            raise ValueError(
                "Candidate limit must be positive."
            )

        self.matching_rules = matching_rules or MatchingRules()

        self.candidate_limit = candidate_limit

        self.candidate_matcher = CandidateMatcher()

    # ---------------------------------------------------------
    # MAIN MATCHING METHOD
    # ---------------------------------------------------------

    def match_transactions(
        self,
        source_a_transactions: List[Dict[str, Any]],
        source_b_transactions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:

        self.candidate_matcher.clear()

        self.candidate_matcher.build_index(
            source_b_transactions
        )

        matched_transactions = []

        unmatched_source_a = []

        potential_matches = []

        used_source_b: Set[int] = set()

        active_rules = self.matching_rules.get_active_rules()

        if not active_rules:
            active_rules = [
                MatchingRule(
                    rule_id="DEFAULT_COMPOSITE",
                    name="Default Composite Matching",
                    matching_fields=[
                        "reference",
                        "amount",
                        "currency",
                        "transaction_date",
                    ],
                    strategy="COMPOSITE",
                    confidence_threshold=100,
                )
            ]

        # -----------------------------------------------------
        # PROCESS SOURCE A
        # -----------------------------------------------------

        for source_a in source_a_transactions:

            candidates = []

            for rule in active_rules:

                candidates = self.candidate_matcher.find_candidates(
                    source_a,
                    strategy=self._candidate_strategy(rule),
                    limit=self.candidate_limit,
                )

                if candidates:
                    break

            if not candidates:
                unmatched_source_a.append(source_a)
                continue

            evaluated_candidates = []

            for candidate in candidates:

                candidate_position = candidate["position"]

                if candidate_position in used_source_b:
                    continue

                source_b = candidate["record"]

                for rule in active_rules:

                    strategy = MatchingStrategyFactory.create(
                        strategy_name=rule.strategy,
                        matching_fields=rule.matching_fields,
                        amount_tolerance=rule.amount_tolerance,
                        date_tolerance_days=rule.date_tolerance_days,
                        case_sensitive=rule.case_sensitive,
                    )

                    evaluation = strategy.match(
                        source_a,
                        source_b,
                    )

                    evaluation["rule_id"] = rule.rule_id

                    evaluation["rule_name"] = rule.name

                    evaluation["candidate_position"] = (
                        candidate_position
                    )

                    evaluated_candidates.append({
                        "source_b": source_b,
                        "candidate_position": candidate_position,
                        "evaluation": evaluation,
                        "rule": rule,
                    })

            if not evaluated_candidates:
                unmatched_source_a.append(source_a)
                continue

            evaluated_candidates.sort(
                key=lambda item: (
                    item["evaluation"]["confidence"],
                    -item["rule"].priority,
                ),
                reverse=True,
            )

            best = evaluated_candidates[0]

            confidence = best["evaluation"]["confidence"]

            rule = best["rule"]

            # -------------------------------------------------
            # AMBIGUOUS CANDIDATES
            # -------------------------------------------------

            equally_ranked = [
                item
                for item in evaluated_candidates
                if (
                    item["evaluation"]["confidence"] == confidence
                    and item["evaluation"]["matched"]
                )
            ]

            if len(equally_ranked) > 1:

                potential_matches.append({
                    "source_a": source_a,
                    "candidates": [
                        {
                            "source_b": item["source_b"],
                            "confidence": item["evaluation"]["confidence"],
                            "rule_id": item["rule"].rule_id,
                        }
                        for item in equally_ranked
                    ],
                    "reason": "MULTIPLE_EQUAL_MATCH_CANDIDATES",
                })

                continue

            # -------------------------------------------------
            # ACCEPT OR REJECT MATCH
            # -------------------------------------------------

            if (
                best["evaluation"]["matched"]
                and confidence >= rule.confidence_threshold
            ):

                candidate_position = best["candidate_position"]

                used_source_b.add(candidate_position)

                matched_transactions.append({
                    "source_a": source_a,
                    "source_b": best["source_b"],
                    "match_type": best["evaluation"]["strategy"],
                    "matching_rule_id": rule.rule_id,
                    "matching_rule_name": rule.name,
                    "confidence_score": confidence,
                    "comparisons": best["evaluation"]["comparisons"],
                })

            elif (
                confidence > 0
                and rule.allow_partial_matching
            ):

                potential_matches.append({
                    "source_a": source_a,
                    "source_b": best["source_b"],
                    "confidence_score": confidence,
                    "matching_rule_id": rule.rule_id,
                    "reason": "PARTIAL_MATCH",
                })

            else:

                unmatched_source_a.append(source_a)

        # -----------------------------------------------------
        # IDENTIFY UNMATCHED SOURCE B
        # -----------------------------------------------------

        unmatched_source_b = [
            record
            for position, record in enumerate(source_b_transactions)
            if position not in used_source_b
        ]

        return {
            "matched_transactions": matched_transactions,
            "unmatched_source_a": unmatched_source_a,
            "unmatched_source_b": unmatched_source_b,
            "potential_matches": potential_matches,
            "matching_statistics": {
                "source_a_count": len(source_a_transactions),
                "source_b_count": len(source_b_transactions),
                "matched_count": len(matched_transactions),
                "unmatched_source_a_count": len(unmatched_source_a),
                "unmatched_source_b_count": len(unmatched_source_b),
                "potential_match_count": len(potential_matches),
            },
        }

    # ---------------------------------------------------------
    # CANDIDATE STRATEGY
    # ---------------------------------------------------------

    @staticmethod
    def _candidate_strategy(rule: MatchingRule) -> str:

        strategy = rule.strategy.upper()

        if strategy == "REFERENCE":
            return "REFERENCE"

        if strategy in ("COMPOSITE", "EXACT", "FUZZY"):
            return "COMPOSITE"

        if strategy == "AMOUNT_CURRENCY":
            return "AMOUNT_CURRENCY"

        return "COMPOSITE"
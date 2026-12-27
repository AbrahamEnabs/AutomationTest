from abc import ABC, abstractmethod
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from typing import Any, Dict, Optional


class MatchingStrategyError(Exception):
    """Raised when a matching strategy fails."""


class BaseMatchingStrategy(ABC):
    """
    Abstract base class for transaction matching strategies.
    """

    def __init__(
        self,
        amount_tolerance: Decimal = Decimal("0.00"),
        date_tolerance_days: int = 0,
        case_sensitive: bool = False,
    ):

        self.amount_tolerance = Decimal(
            str(amount_tolerance)
        )

        self.date_tolerance_days = date_tolerance_days
        self.case_sensitive = case_sensitive

    @abstractmethod
    def match(
        self,
        source_a: Dict[str, Any],
        source_b: Dict[str, Any],
    ) -> Dict[str, Any]:
        pass

    # ---------------------------------------------------------
    # SHARED NORMALISATION
    # ---------------------------------------------------------

    def normalise_string(self, value: Any) -> Optional[str]:

        if value is None:
            return None

        value = str(value).strip()

        if not self.case_sensitive:
            value = value.upper()

        return value or None

    @staticmethod
    def normalise_decimal(value: Any) -> Optional[Decimal]:

        if value is None:
            return None

        try:
            result = Decimal(str(value))

            if not result.is_finite():
                return None

            return result

        except (InvalidOperation, ValueError, TypeError):
            return None

    @staticmethod
    def normalise_date(value: Any) -> Optional[date]:

        if value is None:
            return None

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        if isinstance(value, str):

            try:
                return datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                ).date()

            except ValueError:
                try:
                    return date.fromisoformat(value)
                except ValueError:
                    return None

        return None

    def compare_amounts(
        self,
        amount_a: Any,
        amount_b: Any,
    ) -> bool:

        a = self.normalise_decimal(amount_a)
        b = self.normalise_decimal(amount_b)

        if a is None or b is None:
            return False

        return abs(a - b) <= self.amount_tolerance

    def compare_dates(
        self,
        date_a: Any,
        date_b: Any,
    ) -> bool:

        a = self.normalise_date(date_a)
        b = self.normalise_date(date_b)

        if a is None or b is None:
            return False

        difference = abs((a - b).days)

        return difference <= self.date_tolerance_days


class ExactMatchingStrategy(BaseMatchingStrategy):
    """
    Matches transactions when all configured fields are equal.
    """

    def __init__(
        self,
        matching_fields=None,
        **kwargs,
    ):

        super().__init__(**kwargs)

        self.matching_fields = matching_fields or [
            "reference",
            "amount",
            "currency",
        ]

    def match(self, source_a, source_b):

        comparisons = {}

        for field in self.matching_fields:

            value_a = source_a.get(field)
            value_b = source_b.get(field)

            if field == "amount":

                comparisons[field] = self.compare_amounts(
                    value_a,
                    value_b,
                )

            elif field == "transaction_date":

                comparisons[field] = self.compare_dates(
                    value_a,
                    value_b,
                )

            else:

                comparisons[field] = (
                    self.normalise_string(value_a)
                    == self.normalise_string(value_b)
                    and value_a is not None
                    and value_b is not None
                )

        matched = all(comparisons.values())

        return {
            "matched": matched,
            "confidence": 100.0 if matched else 0.0,
            "strategy": "EXACT",
            "comparisons": comparisons,
        }


class ReferenceMatchingStrategy(BaseMatchingStrategy):
    """
    Uses transaction reference as the primary matching key.
    """

    def match(self, source_a, source_b):

        reference_a = self.normalise_string(
            source_a.get("reference")
        )

        reference_b = self.normalise_string(
            source_b.get("reference")
        )

        matched = (
            reference_a is not None
            and reference_a == reference_b
        )

        return {
            "matched": matched,
            "confidence": 100.0 if matched else 0.0,
            "strategy": "REFERENCE",
            "comparisons": {
                "reference": matched,
            },
        }


class CompositeMatchingStrategy(BaseMatchingStrategy):
    """
    Uses multiple transaction attributes to calculate a match score.
    """

    def __init__(
        self,
        matching_fields=None,
        weights=None,
        **kwargs,
    ):

        super().__init__(**kwargs)

        self.matching_fields = matching_fields or [
            "reference",
            "amount",
            "currency",
            "transaction_date",
        ]

        self.weights = weights or {
            "reference": 40,
            "amount": 30,
            "currency": 15,
            "transaction_date": 15,
        }

    def match(self, source_a, source_b):

        comparisons = {}
        total_weight = 0
        earned_weight = 0

        for field in self.matching_fields:

            weight = self.weights.get(field, 1)

            total_weight += weight

            value_a = source_a.get(field)
            value_b = source_b.get(field)

            if field == "amount":

                matched = self.compare_amounts(
                    value_a,
                    value_b,
                )

            elif field == "transaction_date":

                matched = self.compare_dates(
                    value_a,
                    value_b,
                )

            else:

                normalised_a = self.normalise_string(value_a)
                normalised_b = self.normalise_string(value_b)

                matched = (
                    normalised_a is not None
                    and normalised_a == normalised_b
                )

            comparisons[field] = matched

            if matched:
                earned_weight += weight

        confidence = (
            (earned_weight / total_weight) * 100
            if total_weight > 0
            else 0
        )

        return {
            "matched": confidence == 100.0,
            "confidence": round(confidence, 2),
            "strategy": "COMPOSITE",
            "comparisons": comparisons,
        }


class FuzzyMatchingStrategy(BaseMatchingStrategy):
    """
    Performs approximate string matching.

    Intended for fields such as transaction descriptions and narrations.
    Fuzzy matches should be reviewed or subject to a confidence threshold.
    """

    def __init__(
        self,
        fields=None,
        similarity_threshold: float = 0.90,
        **kwargs,
    ):

        super().__init__(**kwargs)

        if not 0 <= similarity_threshold <= 1:
            raise ValueError(
                "Similarity threshold must be between 0 and 1."
            )

        self.fields = fields or [
            "reference",
            "description",
        ]

        self.similarity_threshold = similarity_threshold

    def match(self, source_a, source_b):

        comparisons = {}

        scores = []

        for field in self.fields:

            value_a = self.normalise_string(
                source_a.get(field)
            )

            value_b = self.normalise_string(
                source_b.get(field)
            )

            if not value_a or not value_b:
                similarity = 0.0

            else:
                similarity = SequenceMatcher(
                    None,
                    value_a,
                    value_b,
                ).ratio()

            comparisons[field] = round(similarity, 4)

            scores.append(similarity)

        confidence = (
            sum(scores) / len(scores) * 100
            if scores
            else 0
        )

        matched = (
            bool(scores)
            and all(
                score >= self.similarity_threshold
                for score in scores
            )
        )

        return {
            "matched": matched,
            "confidence": round(confidence, 2),
            "strategy": "FUZZY",
            "comparisons": comparisons,
        }


class MatchingStrategyFactory:
    """
    Creates matching strategy instances based on configuration.
    """

    @staticmethod
    def create(
        strategy_name: str,
        matching_fields=None,
        amount_tolerance=Decimal("0.00"),
        date_tolerance_days=0,
        case_sensitive=False,
        **kwargs,
    ):

        common = {
            "amount_tolerance": amount_tolerance,
            "date_tolerance_days": date_tolerance_days,
            "case_sensitive": case_sensitive,
        }

        strategy_name = strategy_name.upper()

        if strategy_name == "EXACT":

            return ExactMatchingStrategy(
                matching_fields=matching_fields,
                **common,
            )

        if strategy_name == "REFERENCE":

            return ReferenceMatchingStrategy(
                **common,
            )

        if strategy_name == "COMPOSITE":

            return CompositeMatchingStrategy(
                matching_fields=matching_fields,
                **common,
                **kwargs,
            )

        if strategy_name == "FUZZY":

            return FuzzyMatchingStrategy(
                fields=matching_fields,
                **common,
                **kwargs,
            )

        raise MatchingStrategyError(
            f"Unsupported matching strategy: {strategy_name}"
        )
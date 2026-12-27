from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from app.reconciliation_engine.duplicate_detector import (
    DuplicateDetector,
)

from app.reconciliation_engine.matching_engine import (
    MatchingEngine,
)

from app.reconciliation_engine.matching_rules import (
    MatchingRules,
    MatchingRule,
)

from app.reconciliation_engine.reconciliation_results import (
    ReconciliationResults,
)

from app.reconciliation_engine.reconciliation_window import (
    ReconciliationWindow,
)

from app.exception_engine.classifier import (
    ExceptionClassifier,
)


class ReconciliationEngineError(Exception):
    """Raised when reconciliation execution fails."""


class ReconciliationEngine:
    """
    Main orchestration component of ReconX.

    Coordinates the complete reconciliation process between
    two transaction datasets.

    The engine is independent of:
    - FastAPI
    - Streamlit
    - SQLAlchemy
    - PostgreSQL
    - File connectors
    """

    def __init__(
        self,
        matching_rules: Optional[MatchingRules] = None,
        reconciliation_window: Optional[ReconciliationWindow] = None,
        exception_classifier: Optional[ExceptionClassifier] = None,
        duplicate_detector: Optional[DuplicateDetector] = None,
    ):

        self.matching_rules = matching_rules or MatchingRules()

        self.reconciliation_window = reconciliation_window

        self.exception_classifier = (
            exception_classifier or ExceptionClassifier()
        )

        self.duplicate_detector = (
            duplicate_detector or DuplicateDetector()
        )

        self.matching_engine = MatchingEngine(
            matching_rules=self.matching_rules
        )

    # ---------------------------------------------------------
    # MAIN EXECUTION METHOD
    # ---------------------------------------------------------

    def reconcile(
        self,
        source_a_transactions,
        source_b_transactions,
        reconciliation_id: Optional[str] = None,
        reconciliation_run_id: Optional[str] = None,
    ) -> ReconciliationResults:

        results = ReconciliationResults(
            reconciliation_id=reconciliation_id,
            reconciliation_run_id=reconciliation_run_id,
        )

        results.mark_started()

        try:

            # ---------------------------------------------
            # NORMALISE INPUT DATA
            # ---------------------------------------------

            source_a = self._normalise_input(
                source_a_transactions
            )

            source_b = self._normalise_input(
                source_b_transactions
            )

            # ---------------------------------------------
            # APPLY RECONCILIATION WINDOW
            # ---------------------------------------------

            if self.reconciliation_window:

                source_a = (
                    self.reconciliation_window.filter_transactions(
                        source_a
                    )
                )

                source_b = (
                    self.reconciliation_window.filter_transactions(
                        source_b
                    )
                )

            results.source_a_count = len(source_a)

            results.source_b_count = len(source_b)

            # ---------------------------------------------
            # DETECT DUPLICATES
            # ---------------------------------------------

            duplicate_a = self.duplicate_detector.detect_duplicates(
                source_a
            )

            duplicate_b = self.duplicate_detector.detect_duplicates(
                source_b
            )

            duplicate_records = []

            for duplicate in duplicate_a["duplicates"]:

                duplicate_records.append({
                    "source": "SOURCE_A",
                    **duplicate,
                })

            for duplicate in duplicate_b["duplicates"]:

                duplicate_records.append({
                    "source": "SOURCE_B",
                    **duplicate,
                })

            results.duplicate_transactions = duplicate_records

            # ---------------------------------------------
            # REMOVE DUPLICATES FROM MATCHING
            # ---------------------------------------------

            duplicate_a_positions = {
                item["position"]
                for item in duplicate_a["duplicates"]
            }

            duplicate_b_positions = {
                item["position"]
                for item in duplicate_b["duplicates"]
            }

            clean_source_a = [
                transaction
                for position, transaction in enumerate(source_a)
                if position not in duplicate_a_positions
            ]

            clean_source_b = [
                transaction
                for position, transaction in enumerate(source_b)
                if position not in duplicate_b_positions
            ]

            # ---------------------------------------------
            # MATCH TRANSACTIONS
            # ---------------------------------------------

            matching_output = self.matching_engine.match_transactions(
                clean_source_a,
                clean_source_b,
            )

            results.matched_transactions = (
                matching_output["matched_transactions"]
            )

            results.unmatched_source_a = (
                matching_output["unmatched_source_a"]
            )

            results.unmatched_source_b = (
                matching_output["unmatched_source_b"]
            )

            results.potential_matches = (
                matching_output["potential_matches"]
            )

            # ---------------------------------------------
            # CLASSIFY EXCEPTIONS
            # ---------------------------------------------

            self._classify_exceptions(results)

            # ---------------------------------------------
            # CALCULATE FINANCIAL TOTALS
            # ---------------------------------------------

            self._calculate_financial_totals(results)

            # ---------------------------------------------
            # COMPLETE RESULTS
            # ---------------------------------------------

            results.metadata.update({
                "duplicate_groups_source_a": len(
                    duplicate_a["duplicate_groups"]
                ),
                "duplicate_groups_source_b": len(
                    duplicate_b["duplicate_groups"]
                ),
                "matching_statistics": (
                    matching_output["matching_statistics"]
                ),
                "reconciliation_window": (
                    self.reconciliation_window.get_status()
                    if self.reconciliation_window
                    else None
                ),
            })

            results.mark_completed()

            return results

        except Exception as exc:

            results.mark_failed(str(exc))

            raise ReconciliationEngineError(
                f"Reconciliation execution failed: {exc}"
            ) from exc

    # ---------------------------------------------------------
    # INPUT NORMALISATION
    # ---------------------------------------------------------

    @staticmethod
    def _normalise_input(data):

        if data is None:
            return []

        if hasattr(data, "to_dicts"):
            return data.to_dicts()

        if hasattr(data, "to_dict"):
            try:
                return data.to_dict(orient="records")
            except TypeError:
                pass

        if isinstance(data, list):

            if not all(isinstance(item, dict) for item in data):
                raise ReconciliationEngineError(
                    "Input records must be dictionaries."
                )

            return data

        if isinstance(data, tuple):
            return ReconciliationEngine._normalise_input(
                list(data)
            )

        raise ReconciliationEngineError(
            "Unsupported transaction input. "
            "Provide a list of dictionaries or a supported DataFrame."
        )

    # ---------------------------------------------------------
    # EXCEPTION CLASSIFICATION
    # ---------------------------------------------------------

    def _classify_exceptions(
        self,
        results: ReconciliationResults,
    ):

        window_closed = (
            self.reconciliation_window.is_closed()
            if self.reconciliation_window
            else True
        )

        # ---------------------------------------------
        # SOURCE A MISSING IN SOURCE B
        # ---------------------------------------------

        for transaction in results.unmatched_source_a:

            classification = self.exception_classifier.classify(
                source_a=transaction,
                source_b=None,
                reconciliation_window_closed=window_closed,
            )

            if classification:
                results.exceptions.append(
                    self._classification_to_dict(
                        classification,
                        transaction,
                        None,
                    )
                )

        # ---------------------------------------------
        # SOURCE B MISSING IN SOURCE A
        # ---------------------------------------------

        for transaction in results.unmatched_source_b:

            classification = self.exception_classifier.classify(
                source_a=None,
                source_b=transaction,
                reconciliation_window_closed=window_closed,
            )

            if classification:
                results.exceptions.append(
                    self._classification_to_dict(
                        classification,
                        None,
                        transaction,
                    )
                )

        # ---------------------------------------------
        # POTENTIAL MATCHES
        # ---------------------------------------------

        for potential in results.potential_matches:

            classification = self.exception_classifier.classify(
                source_a=potential.get("source_a"),
                source_b=potential.get("source_b"),
                potential_match=True,
                reconciliation_window_closed=window_closed,
            )

            if classification:
                results.exceptions.append(
                    self._classification_to_dict(
                        classification,
                        potential.get("source_a"),
                        potential.get("source_b"),
                    )
                )

        # ---------------------------------------------
        # DUPLICATES
        # ---------------------------------------------

        for duplicate in results.duplicate_transactions:

            classification = self.exception_classifier.classify(
                duplicate_count=2,
                reconciliation_window_closed=window_closed,
            )

            if classification:
                results.exceptions.append(
                    self._classification_to_dict(
                        classification,
                        duplicate.get("transaction"),
                        None,
                    )
                )

    @staticmethod
    def _classification_to_dict(
        classification,
        source_a,
        source_b,
    ):

        if hasattr(classification, "to_dict"):
            result = classification.to_dict()
        else:
            result = dict(classification)

        result["source_a"] = source_a
        result["source_b"] = source_b

        return result

    # ---------------------------------------------------------
    # FINANCIAL TOTALS
    # ---------------------------------------------------------

    @staticmethod
    def _to_decimal(value):

        if value is None:
            return Decimal("0.00")

        try:
            amount = Decimal(str(value))

            if not amount.is_finite():
                return Decimal("0.00")

            return amount

        except (InvalidOperation, ValueError, TypeError):
            return Decimal("0.00")

    def _calculate_financial_totals(
        self,
        results: ReconciliationResults,
    ):

        results.source_a_total = sum(
            (
                self._to_decimal(transaction.get("amount"))
                for transaction in results.unmatched_source_a
            ),
            Decimal("0.00"),
        )

        results.source_a_total += sum(
            (
                self._to_decimal(match["source_a"].get("amount"))
                for match in results.matched_transactions
            ),
            Decimal("0.00"),
        )

        results.source_b_total = sum(
            (
                self._to_decimal(transaction.get("amount"))
                for transaction in results.unmatched_source_b
            ),
            Decimal("0.00"),
        )

        results.source_b_total += sum(
            (
                self._to_decimal(match["source_b"].get("amount"))
                for match in results.matched_transactions
            ),
            Decimal("0.00"),
        )

        results.matched_amount = sum(
            (
                self._to_decimal(match["source_a"].get("amount"))
                for match in results.matched_transactions
            ),
            Decimal("0.00"),
        )

        results.unmatched_source_a_amount = sum(
            (
                self._to_decimal(transaction.get("amount"))
                for transaction in results.unmatched_source_a
            ),
            Decimal("0.00"),
        )

        results.unmatched_source_b_amount = sum(
            (
                self._to_decimal(transaction.get("amount"))
                for transaction in results.unmatched_source_b
            ),
            Decimal("0.00"),
        )
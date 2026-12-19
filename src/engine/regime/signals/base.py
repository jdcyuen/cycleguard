from __future__ import annotations


"""
================================================================================
CycleGuard — Market Signal Base Contract
================================================================================

PURPOSE
-------
Defines the abstract interface implemented by all market regime signals.

ARCHITECTURAL POSITION
---------------------
This module establishes the common contract between individual signal
implementations and the SignalAggregator.

RESPONSIBILITIES
----------------
1. Require every signal to expose a unique name.
2. Require every signal to implement evaluate().
3. Define the expected structure of signal evaluation results.
4. Establish consistent documentation and typing expectations.

SIGNAL RESULT CONTRACT
----------------------
Every signal evaluation should return a dictionary containing:

    status:
        Signal classification, such as bullish, neutral, bearish,
        strong, weak, calm, elevated, or stress.

    evidence:
        Supporting inputs, calculations, comparisons, rules, and
        explanations sufficient to understand the classification.

Additional signal-specific fields are permitted.

ERROR HANDLING
--------------
Implementations should raise meaningful exceptions when required market
data is missing, invalid, or unsuitable for evaluation.

The base class does not suppress implementation errors.

================================================================================
"""

from abc import ABC, abstractmethod
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from engine.regime.evaluation_context import EvaluationContext


class MarketSignal(ABC):
    """
    Abstract contract for all CycleGuard market regime signals.

    Every concrete signal must provide a unique name and implement
    evaluation against supplied market data.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Return the unique identifier for this signal.

        Returns:
            Signal name used by SignalAggregator and RegimeClassifier.
        """
        raise NotImplementedError

    @abstractmethod
    def evaluate(
        self,
        data: dict[str, Any],
        context: EvaluationContext | None = None,
    ) -> dict[str, Any]:
        """
        Evaluate the signal using supplied market data.

        Args:
            data: Market data required by the signal implementation.

        Returns:
            Dictionary containing at minimum:

                status: Signal classification.
                evidence: Supporting evaluation evidence.

            Implementations may include additional signal-specific fields.

        Raises:
            KeyError: If required market data is missing.
            ValueError: If supplied market data is invalid.
            TypeError: If supplied data has an unsupported type.

        Note:
            Concrete implementations may define additional exceptions
            where appropriate.
        """
        raise NotImplementedError

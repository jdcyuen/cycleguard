
"""
Module: credit.py
Purpose: Evaluate credit-market conditions using a two-proxy ratio
         and its 50-day simple moving average benchmark.

Design:
    - Uses the shared CalculationService for SMA calculations.
    - Uses EvaluationContext for consistent dates and caching.
    - Separates validation, calculation, classification, and evidence.
    - Preserves the existing Healthy / Stressed classification rule.

Failure policy:
    - Missing or invalid market data produces an Unknown result.
    - Unexpected calculation or evaluation failures are logged
      and re-raised.
"""

from __future__ import annotations

import logging
from math import isfinite
from typing import TYPE_CHECKING, Any

import pandas as pd

from engine.regime.signals.base import MarketSignal

if TYPE_CHECKING:
    from engine.regime.evaluation_context import EvaluationContext


logger = logging.getLogger(__name__)


class CreditSignal(MarketSignal):
    """Evaluate credit conditions using a configured proxy ratio."""

    SMA_PERIOD: int = 50

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """
        Initialize the credit signal.

        Inputs:
            config: Signal configuration containing exactly two
                    proxy symbols.

        Output:
            None. Stores the configured proxy symbols.
        """
        config = config or {}
        self.inputs: list[str] = config.get("inputs", [])

        logger.debug(
            "CreditSignal initialized with %d inputs.",
            len(self.inputs),
        )

    @property
    def name(self) -> str:
        """
        Return the signal identifier.

        Inputs:
            None.

        Output:
            str: The signal name, 'credit'.
        """
        return "credit"

    def _unknown_result(self, reason: str) -> dict[str, Any]:
        """
        Build a standardized Unknown result.

        Inputs:
            reason: Explanation of why credit conditions could not
                    be evaluated.

        Output:
            dict: Credit result with Unknown status and evidence.
        """
        return {
            "name": self.name,
            "status": "Unknown",
            "inputs": self.inputs,
            "evidence": {
                "raw_inputs": {},
                "calculated_values": {},
                "rule": (
                    "Healthy when the current first-to-second ratio is "
                    "above the 50-day SMA ratio; otherwise Stressed."
                ),
                "why": reason,
            },
        }

    def _validate_inputs(
        self,
        data: dict[str, Any],
        context: EvaluationContext | None,
    ) -> tuple[dict[str, Any], pd.DataFrame]:
        """
        Validate market data and evaluation context.

        Inputs:
            data: Market data containing latest prices and historical
                  closing prices.
            context: Shared evaluation context.

        Output:
            tuple: Validated latest-price dictionary and closes DataFrame.

        Raises:
            ValueError: If required data or context is invalid.
        """
        if not isinstance(data, dict):
            raise ValueError(
                "Credit market data must be a dictionary."
            )

        if context is None:
            raise ValueError(
                "CreditSignal requires an EvaluationContext."
            )

        latest = data.get("latest")
        closes = data.get("closes")

        if not isinstance(latest, dict):
            raise ValueError(
                "Credit latest prices must be a dictionary."
            )

        if not isinstance(closes, pd.DataFrame):
            raise ValueError(
                "Credit closing prices must be a DataFrame."
            )

        if closes.empty:
            raise ValueError(
                "Credit closing-price DataFrame is empty."
            )

        return latest, closes

    def _calculate_sma_values(
        self,
        symbols: list[str],
        closes: pd.DataFrame,
        context: EvaluationContext,
    ) -> dict[str, float] | None:
        """
        Calculate SMA50 for both configured credit proxies.

        Inputs:
            symbols: The two configured proxy symbols.
            closes: Historical closing-price DataFrame.
            context: Shared evaluation context and calculation cache.

        Output:
            dict: SMA50 values keyed by symbol, or None if required
                  historical data is unavailable.

        Raises:
            Exception: Unexpected calculation-service failures are
                       logged and propagated.
        """
        calculation_service = context.calculation_service
        cache = context.cache
        as_of_date = context.as_of_date
        ttl_seconds = context.get_ttl_seconds("sma")

        sma_values: dict[str, float] = {}

        for symbol in symbols:
            if symbol not in closes.columns:
                logger.warning(
                    "Credit input %s skipped: closing prices unavailable.",
                    symbol,
                )
                return None

            prices = closes[symbol].dropna()

            if prices.empty:
                logger.warning(
                    "Credit input %s skipped: no historical closes.",
                    symbol,
                )
                return None

            # Calculate each proxy's SMA independently using the
            # shared service to ensure consistent caching and dates.
            sma50 = calculation_service.calculate_sma(
                prices,
                period=self.SMA_PERIOD,
                symbol=symbol,
                as_of_date=as_of_date,
                price_basis="close",
                cache=cache,
                ttl_seconds=ttl_seconds,
            )

            if pd.isna(sma50) or not isfinite(float(sma50)):
                logger.warning(
                    "Credit input %s skipped: SMA50 unavailable.",
                    symbol,
                )
                return None

            if float(sma50) <= 0:
                logger.warning(
                    "Credit input %s skipped: SMA50 is not positive.",
                    symbol,
                )
                return None

            sma_values[symbol] = float(sma50)

        return sma_values

    def _calculate_current_ratio(
        self,
        latest: dict[str, Any],
        first: str,
        second: str,
    ) -> float | None:
        """
        Calculate the current ratio of the two credit proxies.

        Inputs:
            latest: Latest market prices by symbol.
            first: Numerator proxy symbol.
            second: Denominator proxy symbol.

        Output:
            float: Current first-to-second ratio, or None when
                   prices are missing or invalid.
        """
        try:
            first_price = float(latest[first])
            second_price = float(latest[second])

            if (
                not isfinite(first_price)
                or not isfinite(second_price)
                or first_price <= 0
                or second_price <= 0
            ):
                logger.warning(
                    "Credit ratio skipped: invalid prices for %s/%s.",
                    first,
                    second,
                )
                return None

            return first_price / second_price

        except (TypeError, ValueError, KeyError, ZeroDivisionError):
            logger.exception(
                "Unable to calculate current credit ratio for %s/%s.",
                first,
                second,
            )
            return None

    def _build_result(
        self,
        first: str,
        second: str,
        latest: dict[str, Any],
        sma_values: dict[str, float],
        current_ratio: float,
    ) -> dict[str, Any]:
        """
        Build the credit result and supporting evidence.

        Inputs:
            first: Numerator proxy symbol.
            second: Denominator proxy symbol.
            latest: Latest market prices.
            sma_values: Calculated SMA50 values for both proxies.
            current_ratio: Current first-to-second price ratio.

        Output:
            dict: Credit status, ratios, and explainable evidence.
        """
        ratio_50 = sma_values[first] / sma_values[second]

        # Preserve the existing credit classification rule.
        status = (
            "Healthy"
            if current_ratio > ratio_50
            else "Stressed"
        )

        return {
            "name": self.name,
            "status": status,
            "inputs": self.inputs,
            "ratio_current": current_ratio,
            "ratio_50": ratio_50,
            "evidence": {
                "raw_inputs": {
                    "latest": {
                        first: latest[first],
                        second: latest[second],
                    },
                    "dma50": {
                        first: sma_values[first],
                        second: sma_values[second],
                    },
                },
                "calculated_values": {
                    "ratio_current": current_ratio,
                    "ratio_50": ratio_50,
                    "status": status,
                },
                "comparison": {
                    "first": first,
                    "second": second,
                    "current_ratio": current_ratio,
                    "sma50_ratio": ratio_50,
                    "status": status.upper(),
                },
                "rule": (
                    "Healthy when the current first-to-second ratio is "
                    "above the 50-day SMA ratio; otherwise Stressed."
                ),
                "why": (
                    f"{first}/{second} current ratio is "
                    f"{current_ratio:.4f}, versus the 50-day ratio "
                    f"of {ratio_50:.4f}; result is {status}."
                ),
            },
        }

    def evaluate(
        self,
        data: dict[str, Any],
        context: EvaluationContext | None = None,
    ) -> dict[str, Any]:
        """
        Evaluate credit conditions using the configured proxy ratio.

        Inputs:
            data: Market data containing latest prices and historical
                  closing prices.
            context: Shared EvaluationContext providing calculation
                     services, cache, evaluation date, and TTL settings.

        Output:
            dict: Credit signal result containing status, current ratio,
                  SMA50 ratio, configured inputs, and evidence.

        Failure handling:
            Missing or invalid market data produces Unknown.
            Unexpected failures are logged and re-raised.
        """
        try:
            if len(self.inputs) != 2:
                logger.warning(
                    "Credit evaluation requires exactly two inputs; "
                    "received %d.",
                    len(self.inputs),
                )
                return self._unknown_result(
                    "Credit signal requires exactly two configured inputs."
                )

            latest, closes = self._validate_inputs(data, context)

            first, second = self.inputs

            # Both latest prices must be available.
            if first not in latest or second not in latest:
                logger.warning(
                    "Credit evaluation skipped: latest prices unavailable "
                    "for %s/%s.",
                    first,
                    second,
                )
                return self._unknown_result(
                    "Latest prices are unavailable for one or both proxies."
                )

            sma_values = self._calculate_sma_values(
                self.inputs,
                closes,
                context,
            )

            if sma_values is None:
                return self._unknown_result(
                    "SMA50 could not be calculated for both credit proxies."
                )

            current_ratio = self._calculate_current_ratio(
                latest,
                first,
                second,
            )

            if current_ratio is None:
                return self._unknown_result(
                    "Current credit ratio could not be calculated."
                )

            result = self._build_result(
                first,
                second,
                latest,
                sma_values,
                current_ratio,
            )

            logger.info(
                "Credit evaluated: %s (current ratio %.4f; "
                "SMA50 ratio %.4f).",
                result["status"],
                result["ratio_current"],
                result["ratio_50"],
            )

            return result

        except Exception:
            logger.exception(
                "CreditSignal evaluation failed."
            )
            raise

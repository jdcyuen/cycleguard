
"""
Module: leadership.py
Purpose: Evaluate market leadership using configured market proxies
         and their 50-day simple moving averages.

Design:
    - Uses the shared CalculationService for SMA calculations.
    - Uses EvaluationContext for consistent dates and caching.
    - Separates validation, calculation, classification, and evidence.
    - Returns explainable results for regime evaluation.
    - Logs skipped inputs and evaluation failures.

Failure policy:
    - Missing individual proxy data is logged and skipped.
    - No valid proxies produces an Unknown result.
    - Unexpected calculation or evaluation failures are logged
      and re-raised so upstream components can handle them.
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


class LeadershipSignal(MarketSignal):
    """Evaluate configured market leadership proxies against SMA50."""

    SMA_PERIOD: int = 50

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """
        Initialize the leadership signal.

        Inputs:
            config: Signal configuration containing the list of
                    leadership proxy symbols.

        Output:
            None. Initializes the configured inputs.
        """
        config = config or {}
        self.inputs: list[str] = config.get("inputs", [])

        logger.debug(
            "LeadershipSignal initialized with %d inputs.",
            len(self.inputs),
        )

    @property
    def name(self) -> str:
        """
        Return the signal identifier.

        Inputs:
            None.

        Output:
            str: The signal name, 'leadership'.
        """
        return "leadership"

    def _unknown_result(self, reason: str) -> dict[str, Any]:
        """
        Build a consistent Unknown signal result.

        Inputs:
            reason: Explanation describing why evaluation was unavailable.

        Output:
            dict: Standardized result with Unknown status and evidence.
        """
        return {
            "name": self.name,
            "status": "Unknown",
            "inputs": [],
            "above_50": 0,
            "total": 0,
            "evidence": {
                "raw_inputs": {},
                "calculated_values": {},
                "rule": (
                    "Strong when all valid leadership inputs are above "
                    "their 50-day SMA; Weak when none are above; "
                    "otherwise Mixed."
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
            data: Market data dictionary containing latest prices
                  and historical closing prices.
            context: Shared evaluation context providing calculation
                     services, cache, date, and TTL configuration.

        Output:
            tuple: Validated latest-price dictionary and closing-price
                   DataFrame.

        Raises:
            ValueError: If required data or context is invalid.
        """
        if not isinstance(data, dict):
            raise ValueError(
                "Leadership market data must be a dictionary."
            )

        if context is None:
            raise ValueError(
                "LeadershipSignal requires an EvaluationContext."
            )

        latest = data.get("latest")
        closes = data.get("closes")

        if not isinstance(latest, dict):
            raise ValueError(
                "Leadership latest prices must be a dictionary."
            )

        if not isinstance(closes, pd.DataFrame):
            raise ValueError(
                "Leadership closing prices must be a DataFrame."
            )

        if closes.empty:
            raise ValueError(
                "Leadership closing-price DataFrame is empty."
            )

        return latest, closes

    def _calculate_leadership_data(
        self,
        latest: dict[str, Any],
        closes: pd.DataFrame,
        context: EvaluationContext,
    ) -> tuple[dict[str, float], dict[str, float], list[str]]:
        """
        Calculate SMA50 and classify each valid leadership proxy.

        Inputs:
            latest: Latest market prices by symbol.
            closes: Historical closing prices indexed by date.
            context: Shared evaluation context and calculation cache.

        Output:
            tuple containing:
                latest_values: Valid latest prices.
                sma_values: Calculated 50-day simple moving averages.
                valid_inputs: Symbols successfully evaluated.

        Notes:
            Individual symbols with missing or invalid data are skipped.
            SMA calculations use the shared CalculationService.
        """
        latest_values: dict[str, float] = {}
        sma_values: dict[str, float] = {}
        valid_inputs: list[str] = []

        calculation_service = context.calculation_service
        cache = context.cache
        as_of_date = context.as_of_date
        ttl_seconds = context.get_ttl_seconds("sma")

        for symbol in self.inputs:
            # Skip symbols that are not present in both market-data sources.
            if symbol not in latest or symbol not in closes.columns:
                logger.warning(
                    "Leadership input %s skipped: market data unavailable.",
                    symbol,
                )
                continue

            try:
                current_price = float(latest[symbol])

                # Reject invalid prices before performing calculations.
                if not isfinite(current_price) or current_price <= 0:
                    logger.warning(
                        "Leadership input %s skipped: invalid latest price.",
                        symbol,
                    )
                    continue

                prices = closes[symbol].dropna()

                if prices.empty:
                    logger.warning(
                        "Leadership input %s skipped: no historical closes.",
                        symbol,
                    )
                    continue

                # Use the shared calculation service to maintain
                # consistent SMA calculations and cache behavior.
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
                        "Leadership input %s skipped: SMA50 unavailable.",
                        symbol,
                    )
                    continue

                # Store only successfully evaluated symbols.
                valid_inputs.append(symbol)
                latest_values[symbol] = current_price
                sma_values[symbol] = float(sma50)

                logger.debug(
                    "Leadership input %s: price=%.2f, SMA50=%.2f.",
                    symbol,
                    current_price,
                    float(sma50),
                )

            except (TypeError, ValueError, KeyError):
                # An invalid individual input should not prevent
                # evaluation of the remaining leadership proxies.
                logger.exception(
                    "Leadership input %s could not be evaluated.",
                    symbol,
                )
                continue

        return latest_values, sma_values, valid_inputs

    def _classify_leadership(
        self,
        above_50: int,
        total: int,
    ) -> str:
        """
        Classify market leadership strength.

        Inputs:
            above_50: Number of valid proxies trading above SMA50.
            total: Total number of valid proxies evaluated.

        Output:
            str: Strong, Weak, or Mixed.

        Raises:
            ValueError: If the supplied counts are inconsistent.
        """
        if total <= 0 or above_50 < 0 or above_50 > total:
            raise ValueError(
                f"Invalid leadership counts: {above_50}/{total}."
            )

        if above_50 == total:
            return "Strong"

        if above_50 == 0:
            return "Weak"

        return "Mixed"

    def _build_result(
        self,
        latest_values: dict[str, float],
        sma_values: dict[str, float],
        valid_inputs: list[str],
    ) -> dict[str, Any]:
        """
        Build the final leadership result and supporting evidence.

        Inputs:
            latest_values: Valid latest market prices.
            sma_values: Corresponding calculated SMA50 values.
            valid_inputs: Successfully evaluated proxy symbols.

        Output:
            dict: Complete leadership result with status, counts,
                  raw inputs, calculated values, and explanation.
        """
        total = len(valid_inputs)

        # Count proxies trading above their respective 50-day averages.
        above_50 = sum(
            latest_values[symbol] > sma_values[symbol]
            for symbol in valid_inputs
        )

        status = self._classify_leadership(above_50, total)

        result = {
            "name": self.name,
            "status": status,
            "inputs": valid_inputs,
            "above_50": above_50,
            "total": total,
            "evidence": {
                "raw_inputs": {
                    "latest": latest_values,
                    "dma50": sma_values,
                },
                "calculated_values": {
                    "above_50": above_50,
                    "total": total,
                    "status": status,
                },
                "rule": (
                    "Strong when all valid leadership inputs are above "
                    "their 50-day SMA; Weak when none are above; "
                    "otherwise Mixed."
                ),
                "why": (
                    f"{above_50} of {total} leadership inputs are "
                    f"above their 50-day SMA."
                ),
            },
        }

        return result

    def evaluate(
        self,
        data: dict[str, Any],
        context: EvaluationContext | None = None,
    ) -> dict[str, Any]:
        """
        Evaluate market leadership across configured proxies.

        Inputs:
            data: Market data containing latest prices and historical
                  closing prices.
            context: Shared EvaluationContext containing the calculation
                     service, cache, evaluation date, and TTL settings.

        Output:
            dict: Leadership signal result containing:
                  - name
                  - status
                  - inputs
                  - above_50
                  - total
                  - evidence

        Failure handling:
            Missing individual proxy data is logged and skipped.
            If no valid proxies remain, an Unknown result is returned.
            Unexpected failures are logged and re-raised.
        """
        try:
            if not self.inputs:
                logger.warning(
                    "Leadership evaluation skipped: no inputs configured."
                )
                return self._unknown_result(
                    "No leadership inputs are configured."
                )

            latest, closes = self._validate_inputs(data, context)

            # Calculate each proxy independently using the shared service.
            latest_values, sma_values, valid_inputs = (
                self._calculate_leadership_data(
                    latest,
                    closes,
                    context,
                )
            )

            if not valid_inputs:
                logger.warning(
                    "Leadership evaluation produced no valid inputs."
                )
                return self._unknown_result(
                    "No configured leadership inputs have valid price "
                    "and SMA50 data."
                )

            result = self._build_result(
                latest_values,
                sma_values,
                valid_inputs,
            )

            logger.info(
                "Leadership evaluated: %s (%d of %d above SMA50).",
                result["status"],
                result["above_50"],
                result["total"],
            )

            return result

        except Exception:
            logger.exception(
                "LeadershipSignal evaluation failed."
            )
            raise

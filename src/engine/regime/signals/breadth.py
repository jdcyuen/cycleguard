
"""
Module: breadth.py

Purpose:
    Evaluate market breadth using the percentage of configured ETFs trading
    above their respective 50-day simple moving averages (SMA50).

Responsibilities:
    - Validate market data and the shared EvaluationContext.
    - Calculate constituent SMA50 values through CalculationService.
    - Classify valid constituents as passing or failing.
    - Calculate aggregate breadth.
    - Produce detailed, explainable evaluation evidence.

Design:
    - Uses EvaluationContext for shared calculation services and caching.
    - Keeps market interpretation within the signal layer.
    - Does not retrieve market data or implement SMA mathematics.
    - Skips unavailable or invalid individual constituents.
    - Propagates calculation failures rather than returning misleading results.
    - Separates validation, calculation, classification, and evidence creation.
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


class BreadthSignal(MarketSignal):
    """
    Evaluate market breadth using configured securities and their SMA50.

    A constituent passes when its latest valid closing price is greater
    than its calculated 50-day simple moving average.

    Only constituents with valid current prices and finite SMA50 values
    contribute to the aggregate breadth percentage.
    """

    SMA_PERIOD: int = 50

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """
        Initialize the breadth signal from regime configuration.

        Args:
            config: Signal configuration containing:
                - inputs: List of ETF symbols used to measure breadth.
                - thresholds: Optional strong, neutral, and weak
                  classification thresholds.

        Returns:
            None: Initializes the signal configuration and thresholds.
        """
        self.config = config or {}
        self.proxies: list[str] = self.config.get("inputs", [])

        thresholds = self.config.get("thresholds", {})

        self.strong_threshold: float = thresholds.get("strong", 65)
        self.neutral_threshold: float = thresholds.get("neutral", 50)
        self.weak_threshold: float = thresholds.get("weak", 35)

        logger.debug(
            "BreadthSignal initialized: constituents=%d, "
            "strong_threshold=%.2f, neutral_threshold=%.2f, "
            "weak_threshold=%.2f.",
            len(self.proxies),
            self.strong_threshold,
            self.neutral_threshold,
            self.weak_threshold,
        )

    @property
    def name(self) -> str:
        """
        Return the registered signal name.

        Args:
            None.

        Returns:
            str: The registered signal name, "breadth".
        """
        return "breadth"

    def _validate_inputs(
        self,
        data: dict[str, Any],
        context: EvaluationContext | None,
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        """
        Validate the inputs required for breadth calculations.

        Args:
            data: Market data containing:
                - closes: Historical closing prices as a DataFrame.
                - latest: Dictionary of latest prices keyed by symbol.
            context: Shared EvaluationContext containing the calculation
                service, cache, and evaluation date.

        Returns:
            tuple: A tuple containing:
                - closes: Historical closing prices.
                - latest: Latest prices keyed by symbol.

        Raises:
            ValueError: If the context or required market data is invalid.
        """
        if context is None:
            raise ValueError(
                "BreadthSignal requires an EvaluationContext "
                "for shared SMA calculations."
            )

        if not isinstance(data, dict):
            raise ValueError(
                "BreadthSignal requires market data as a dictionary."
            )

        closes = data.get("closes")

        if not isinstance(closes, pd.DataFrame) or closes.empty:
            raise ValueError(
                "BreadthSignal requires non-empty closing-price history."
            )

        latest = data.get("latest")

        if not isinstance(latest, dict):
            raise ValueError(
                "BreadthSignal requires a latest-price dictionary."
            )

        return closes, latest

    def _calculate_constituent_data(
        self,
        closes: pd.DataFrame,
        latest: dict[str, Any],
        context: EvaluationContext,
    ) -> tuple[
        dict[str, float],
        dict[str, float],
        list[str],
        list[str],
    ]:
        """
        Calculate SMA50 and classify each valid configured constituent.

        Args:
            closes: Historical closing prices indexed by date,
                with ETF symbols as columns.
            latest: Latest closing prices keyed by ETF symbol.
            context: Shared EvaluationContext providing CalculationService,
                the calculation cache, and the evaluation date.

        Returns:
            tuple: A tuple containing:
                - valid_latest: Valid latest prices keyed by symbol.
                - dma50: Calculated SMA50 values keyed by symbol.
                - passing: Symbols trading above their SMA50.
                - failing: Symbols trading at or below their SMA50.

        Notes:
            Missing constituents, invalid prices, and insufficient history
            are skipped. Unexpected calculation errors propagate to the
            calling evaluate method.
        """
        # Reuse the shared calculation service and cache for consistency
        # with other regime signals evaluated during the same cycle.
        calculation_service = context.calculation_service
        cache = context.cache
        as_of_date = context.as_of_date
        sma_ttl = context.get_ttl_seconds("sma")

        valid_latest: dict[str, float] = {}
        dma50: dict[str, float] = {}
        passing: list[str] = []
        failing: list[str] = []

        for proxy in self.proxies:
            # Both the latest price and historical series are required.
            if proxy not in latest or proxy not in closes.columns:
                logger.warning(
                    "Breadth constituent unavailable: symbol=%s. "
                    "Skipping constituent.",
                    proxy,
                )
                continue

            prices = closes[proxy].dropna()

            if prices.empty:
                logger.warning(
                    "Breadth constituent has no valid closing prices: "
                    "symbol=%s.",
                    proxy,
                )
                continue

            # Convert the latest price to float before performing comparisons.
            # Invalid values must not contaminate aggregate breadth.
            try:
                current = float(latest[proxy])
            except (TypeError, ValueError, OverflowError):
                logger.warning(
                    "Breadth constituent has a non-numeric latest price: "
                    "symbol=%s, value=%s.",
                    proxy,
                    latest[proxy],
                )
                continue

            if not isfinite(current):
                logger.warning(
                    "Breadth constituent has a non-finite latest price: "
                    "symbol=%s, value=%s.",
                    proxy,
                    current,
                )
                continue

            # Delegate SMA mathematics and caching to CalculationService.
            # This keeps calculations consistent across regime signals.
            sma50_value = calculation_service.calculate_sma(
                prices=prices,
                period=self.SMA_PERIOD,
                symbol=proxy,
                as_of_date=as_of_date,
                price_basis="close",
                cache=cache,
                ttl_seconds=sma_ttl,
            )

            # An incomplete rolling window produces NaN.
            # Such a constituent cannot be classified reliably.
            if not isfinite(sma50_value):
                logger.warning(
                    "Insufficient valid history for SMA50: "
                    "symbol=%s, observations=%d.",
                    proxy,
                    len(prices),
                )
                continue

            valid_latest[proxy] = current
            dma50[proxy] = sma50_value

            # A constituent passes only when its latest price is
            # strictly greater than its 50-day moving average.
            if current > sma50_value:
                passing.append(proxy)
                classification = "PASS"
            else:
                failing.append(proxy)
                classification = "FAIL"

            logger.debug(
                "Breadth constituent evaluated: symbol=%s, "
                "current=%.4f, SMA50=%.4f, status=%s.",
                proxy,
                current,
                sma50_value,
                classification,
            )

        return valid_latest, dma50, passing, failing

    def _classify_breadth(self, pct_above_50: float) -> str:
        """
        Classify aggregate market breadth using configured thresholds.

        Args:
            pct_above_50: Percentage of valid constituents trading
                above their 50-day SMA.

        Returns:
            str: Breadth classification:
                - "Strong": Above the strong threshold.
                - "Improving": At or above the weak threshold.
                - "Weak": Below the weak threshold.

        Notes:
            The existing classification rules are preserved.
            The neutral threshold is retained for evidence but is not
            currently used in the classification decision.
        """
        if pct_above_50 > self.strong_threshold:
            return "Strong"

        if pct_above_50 >= self.weak_threshold:
            return "Improving"

        return "Weak"

    def _build_unknown_result(self) -> dict[str, Any]:
        """
        Build a consistent result when no constituents are valid.

        Args:
            None.

        Returns:
            dict: An Unknown breadth result containing zero valid
                constituents and a complete evidence structure.
        """
        return {
            "status": "Unknown",
            "value": 0,
            "passing": [],
            "failing": [],
            "valid_total": 0,
            "evidence": {
                "raw_inputs": {
                    "latest": {},
                    "dma50": {},
                },
                "calculated_values": {
                    "pct_above_50": 0,
                    "passing_count": 0,
                    "failing_count": 0,
                    "valid_total": 0,
                },
                "etfs": {},
                "thresholds": {
                    "strong": self.strong_threshold,
                    "neutral": self.neutral_threshold,
                    "weak": self.weak_threshold,
                },
                "rule": (
                    "Strong when the percentage of securities above their "
                    "50-day SMA is above the strong threshold; "
                    "Improving when it is at or above the weak threshold; "
                    "otherwise Weak."
                ),
                "why": (
                    "Breadth is unknown because no configured "
                    "constituents have valid SMA50 data."
                ),
            },
        }

    def _build_evidence(
        self,
        latest: dict[str, float],
        dma50: dict[str, float],
        passing: list[str],
        failing: list[str],
        pct_above_50: float,
    ) -> dict[str, Any]:
        """
        Build constituent-level and aggregate explanatory evidence.

        Args:
            latest: Valid latest prices keyed by symbol.
            dma50: Valid calculated SMA50 values keyed by symbol.
            passing: Symbols trading above their SMA50.
            failing: Symbols trading at or below their SMA50.
            pct_above_50: Percentage of valid constituents trading
                above their SMA50.

        Returns:
            dict: Evidence containing:
                - raw_inputs: Valid latest prices and SMA50 values.
                - calculated_values: Aggregate breadth calculations.
                - etfs: Individual ETF prices, SMA50 values, and status.
                - thresholds: Configured classification thresholds.
                - rule: Classification methodology.
                - why: Human-readable explanation of the result.
        """
        valid_total = len(dma50)

        # Build evidence only for constituents with valid price and SMA50.
        etf_evidence = {
            proxy: {
                "current": latest[proxy],
                "sma50": dma50[proxy],
                "status": (
                    "PASS"
                    if latest[proxy] > dma50[proxy]
                    else "FAIL"
                ),
            }
            for proxy in dma50
        }

        return {
            "raw_inputs": {
                "latest": latest,
                "dma50": dma50,
            },
            "calculated_values": {
                "pct_above_50": pct_above_50,
                "passing_count": len(passing),
                "failing_count": len(failing),
                "valid_total": valid_total,
            },
            "etfs": etf_evidence,
            "thresholds": {
                "strong": self.strong_threshold,
                "neutral": self.neutral_threshold,
                "weak": self.weak_threshold,
            },
            "rule": (
                "Strong when the percentage of securities above their "
                "50-day SMA is above the strong threshold; "
                "Improving when it is at or above the weak threshold; "
                "otherwise Weak."
            ),
            "why": (
                f"{len(passing)} of {valid_total} securities are above "
                f"their 50-day SMA ({pct_above_50:.1f}%). "
                f"Passing: {', '.join(passing) or 'none'}. "
                f"Failing: {', '.join(failing) or 'none'}."
            ),
        }

    def evaluate(
        self,
        data: dict[str, Any],
        context: EvaluationContext | None = None,
    ) -> dict[str, Any]:
        """
        Evaluate market breadth and return its classification and evidence.

        Args:
            data: Market data containing historical closing prices
                and latest prices.
            context: Shared EvaluationContext used for SMA50 calculations,
                caching, and consistent evaluation dates.

        Returns:
            dict: Breadth evaluation containing:
                - status: Strong, Improving, Weak, or Unknown.
                - value: Percentage of valid constituents above SMA50.
                - passing: Constituents trading above their SMA50.
                - failing: Constituents trading at or below their SMA50.
                - valid_total: Number of valid constituents.
                - evidence: Detailed calculation and constituent evidence.

        Raises:
            ValueError: If required evaluation inputs are invalid.
            Exception: If an unexpected calculation or evaluation error
                occurs. The exception is logged and re-raised.
        """
        try:
            closes, latest = self._validate_inputs(data, context)

            (
                valid_latest,
                dma50,
                passing,
                failing,
            ) = self._calculate_constituent_data(
                closes=closes,
                latest=latest,
                context=context,
            )

            valid_total = len(dma50)

            if valid_total == 0:
                logger.warning(
                    "Breadth evaluation produced no valid constituents."
                )
                return self._build_unknown_result()

            # Calculate the percentage of valid constituents above SMA50.
            # Invalid or unavailable constituents are excluded from the
            # denominator so they cannot distort the breadth measurement.
            pct_above_50 = (len(passing) / valid_total) * 100

            status = self._classify_breadth(pct_above_50)

            evidence = self._build_evidence(
                latest=valid_latest,
                dma50=dma50,
                passing=passing,
                failing=failing,
                pct_above_50=pct_above_50,
            )

            logger.info(
                "Breadth evaluation completed: status=%s, "
                "percentage_above_SMA50=%.2f%%, passing=%d, "
                "failing=%d, valid_total=%d.",
                status,
                pct_above_50,
                len(passing),
                len(failing),
                valid_total,
            )

            return {
                "status": status,
                "value": pct_above_50,
                "passing": passing,
                "failing": failing,
                "valid_total": valid_total,
                "evidence": evidence,
            }

        except Exception:
            # Do not silently convert calculation failures into Unknown.
            # The regime engine must be able to distinguish missing data
            # from an actual failure in the calculation pipeline.
            logger.exception("BreadthSignal evaluation failed.")
            raise

"""Shared, evaluation-scoped financial calculations."""

from __future__ import annotations

import hashlib
import logging
import time
from datetime import date
from typing import MutableMapping

import pandas as pd
from services.price_structure_analyzer import PriceStructureAnalyzer

logger = logging.getLogger(__name__)


class CalculationService:
    """Calculate reusable indicators without retrieving market data."""
	
    def __init__(
        self,
        price_structure_config: dict | None = None,
    ) -> None:
        """
        Initialize shared calculation components.

        Args:
            price_structure_config: Optional settings controlling
                confirmed pivot and price-structure analysis.
        """
        # Pass the signal-specific configuration to the analyzer.
        # An empty configuration preserves the existing defaults.
        self.price_structure_analyzer = PriceStructureAnalyzer(
            config=price_structure_config or {}
        )
		
    def calculate_pivots(
        self,
        ohlc: pd.DataFrame,
        price_structure_config: dict | None = None,
    ) -> dict:
        """
        Identify confirmed swing highs and lows.

        Delegates pivot calculations to PriceStructureAnalyzer.
        Optional configuration allows the calling signal to supply
        its own pivot settings without changing shared service state.
        """
        try:
            # Use the supplied configuration when provided.
            # Otherwise, retain the analyzer's existing configuration.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.identify_pivots(ohlc)

        except Exception:
            logger.exception(
                "CalculationService failed to identify price pivots."
            )
            raise

    def has_sufficient_swing_points(
        self,
        pivots: dict,
        price_structure_config: dict | None = None,
    ) -> bool:
        """
        Determine whether sufficient confirmed swing points exist.

        Delegates validation and swing-count evaluation to
        PriceStructureAnalyzer using the signal's configuration.
        """
        try:
            # Use a local analyzer when signal-specific settings are supplied.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.has_sufficient_swing_points(pivots)

        except Exception:
            logger.exception(
                "CalculationService failed to validate swing-point sufficiency."
            )
            raise

    def analyze_swing_direction(
        self,
        swing_points: list[dict],
        price_structure_config: dict | None = None,
    ) -> dict:
        """
        Analyze the direction of confirmed swing highs or lows.

        Delegates structural comparison calculations to
        PriceStructureAnalyzer.
        """
        try:
            # Use signal-specific settings without modifying shared state.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.analyze_swing_direction(swing_points)

        except Exception:
            logger.exception(
                "CalculationService failed to analyze swing direction."
            )
            raise
			
    def calculate_directional_consistency(
        self,
        swing_points: list[dict],
        price_structure_config: dict | None = None,
    ) -> dict:
        """
        Calculate the percentage of rising and falling swing comparisons.

        Delegates the structural calculation to PriceStructureAnalyzer.
        """
        try:
            # Use signal-specific settings without modifying shared state.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.calculate_directional_consistency(
                swing_points
            )

        except Exception:
            logger.exception(
                "CalculationService failed to calculate directional consistency."
            )
            raise			

    def classify_directional_consistency(
        self,
        swing_points: list[dict],
        price_structure_config: dict | None = None,
    ) -> str:
        """
        Classify swing direction using the configured consistency threshold.

        Delegates classification to PriceStructureAnalyzer.
        """
        try:
            # Use signal-specific settings without modifying shared state.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.classify_directional_consistency(
                swing_points
            )

        except Exception:
            logger.exception(
                "CalculationService failed to classify directional consistency."
            )
            raise

    def calculate_swing_magnitude(
        self,
        swing_points: list[dict],
        price_structure_config: dict | None = None,
    ) -> dict:
        """
        Calculate the average percentage movement between confirmed swings.

        Delegates the structural calculation to PriceStructureAnalyzer.
        """
        try:
            # Use signal-specific settings without modifying shared state.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.calculate_swing_magnitude(swing_points)

        except Exception:
            logger.exception(
                "CalculationService failed to calculate swing magnitude."
            )
            raise

    def classify_price_structure(
        self,
        swing_high_points: list[dict],
        swing_low_points: list[dict],
        price_structure_config: dict | None = None,
    ) -> str:
        """
        Classify overall price structure using confirmed swing highs and lows.

        Parameters:
            swing_high_points (list[dict]):
                Confirmed swing-high points.
            swing_low_points (list[dict]):
                Confirmed swing-low points.
            price_structure_config (dict | None):
                Optional signal-specific price-structure configuration.

        Returns:
            str: Classified price structure.

        Purpose:
            Delegate reusable price-structure classification to
            PriceStructureAnalyzer.

        Raises:
            Exception: Re-raises calculation errors after logging them.
        """
        try:
            # Use signal-specific settings without modifying shared state.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.classify_price_structure(
                swing_high_points,
                swing_low_points,
            )

        except Exception:
            logger.exception(
                "CalculationService failed to classify price structure."
            )
            raise

    def detect_structure_breaks(
        self,
        ohlc: pd.DataFrame,
        pivots: dict,
        price_structure: str,
        price_structure_config: dict | None = None,
    ) -> dict:
        """
        Detect the latest Break of Structure (BoS) and
        Change of Character (CHoCH).

        Parameters:
            ohlc (pd.DataFrame):
                Historical OHLC observations containing closing prices.
            pivots (dict):
                Confirmed swing highs and lows produced by calculate_pivots().
            price_structure (str):
                Established bullish or bearish market structure.
            price_structure_config (dict | None):
                Optional signal-specific price-structure configuration.

        Returns:
            dict:
                Latest BoS and CHoCH events, independently represented.
                Each event is None when no qualifying break is detected.

        Purpose:
            Delegate reusable structure-break calculations to
            PriceStructureAnalyzer while keeping signals independent
            of the specialized analyzer implementation.

        Raises:
            Exception: Re-raises calculation errors after logging them.
        """
        try:
            # Use the shared analyzer unless signal-specific configuration
            # requires a separately configured analyzer instance.
            analyzer = self.price_structure_analyzer

            if price_structure_config is not None:
                analyzer = PriceStructureAnalyzer(
                    config=price_structure_config
                )

            return analyzer.detect_price_structure_breaks(
                ohlc=ohlc,
                pivots=pivots,
                price_structure=price_structure,
            )

        except Exception:
            logger.exception(
                "CalculationService failed to detect structure breaks."
            )
            raise

    # ------------------------------------------------------------------
    # CALCULATE SIMPLE MOVING AVERAGE (SMA)
    #
    # Method signature:
    #   prices      : Historical closing prices for one security, represented as a pandas Series.
    #   period      : Number of trading observations used in the moving average.Number of trading observations used in the moving average.(e.g. 50 or 200).
    #   symbol      : Security ticker used to identify the calculation.
    #   cache       : Shared dictionary containing previously calculated results and their expiration times.
    #   ttl_seconds : How long a cached result remains valid, in seconds. Example	1800 = 30 minutes
    #
    # Returns:
    #   float       : Most recent SMA value.
    #
    # Purpose:
    #   Centralizes SMA calculations so multiple signals and services
    #   can reuse consistent results during one market evaluation.
    # ------------------------------------------------------------------
    def calculate_sma(
        self,
        prices: pd.Series,
        period: int,
        symbol: str,
        as_of_date: date,
        price_basis: str,
        cache: MutableMapping[str, tuple[float, float]],
        ttl_seconds: int,
    ) -> float:
        """Return the latest simple moving average, using the supplied cache."""
        if period <= 0:
            raise ValueError("SMA period must be greater than zero.")
        if ttl_seconds < 0:
            raise ValueError("Cache TTL cannot be negative.")
        if not symbol.strip():
            raise ValueError("Symbol cannot be empty.")
        if not price_basis.strip():
            raise ValueError("Price basis cannot be empty.")
        if not isinstance(as_of_date, date):
            raise TypeError("as_of_date must be a datetime.date.")

        if prices.empty:
            raise ValueError("SMA price series cannot be empty.")

        # The period parameter selects the SMA window (50, 200, or another period).
        # A zero TTL disables caching but still performs the calculation.
        if ttl_seconds == 0:
            logger.debug(
                "Calculating SMA-%d for %s as of %s; cache disabled.",
                period,
                symbol,
                as_of_date,
            )
            return float(
                prices.dropna().rolling(window=period).mean().iloc[-1]
            )

        fingerprint = hashlib.sha256(
            pd.util.hash_pandas_object(prices, index=True).values.tobytes()
        ).hexdigest()

        #example format of the key: sma|^GSPC|50|2026-12-18|adjusted_close|<fingerprint>
        cache_key = (
            f"sma|{symbol}|{period}|{as_of_date.isoformat()}|"
            f"{price_basis}|{fingerprint}"
        )
        now = time.monotonic()

        cached = cache.get(cache_key)
        logger.debug(
            "Cache lookup: key=%s, retrieved_value=%s",
            cache_key,
            cached,
        )

        if cached is not None:
            value, expires_at = cached
            if now < expires_at:
                logger.debug(
                    "Retrieved SMA-%d for %s as of %s from cache: %.4f.",
                    period,
                    symbol,
                    as_of_date,
                    value,
                )
                return value
            del cache[cache_key]

        logger.debug(
            "Calculating SMA-%d for %s as of %s.",
            period,
            symbol,
            as_of_date,
        )
        value = float(prices.dropna().rolling(window=period).mean().iloc[-1])

        # Insert the calculated value and its expiration time into the cache.
        cache[cache_key] = (value, now + ttl_seconds)

        return value

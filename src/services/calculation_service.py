"""Shared, evaluation-scoped financial calculations."""

from __future__ import annotations

import hashlib
import logging
import math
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
                Current overall price-structure classification, retained
                for validation and comparison with the final historical
                structural direction. Historical event classification
                does not depend on this current value.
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
    # CALCULATE PERCENTAGE DIFFERENCE
    # ------------------------------------------------------------------
    def calculate_percentage_difference(
        self,
        value: float,
        reference_value: float,
    ) -> float:
        """Return the signed percentage difference from a reference value."""
        try:
            if not math.isfinite(value) or not math.isfinite(reference_value):
                raise ValueError("Values must be finite numbers.")

            if reference_value == 0:
                raise ValueError("Reference value cannot be zero.")

            return ((value - reference_value) / reference_value) * 100.0

        except (TypeError, ValueError):
            logger.exception(
                "CalculationService failed to calculate percentage difference."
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
        if not isinstance(period, int) or isinstance(period, bool):
            raise TypeError("SMA period must be an integer.")
        if period <= 0:
            raise ValueError("SMA period must be greater than zero.")

        if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool):
            raise TypeError("Cache TTL must be an integer.")
        if ttl_seconds < 0:
            raise ValueError("Cache TTL cannot be negative.")

        if not isinstance(symbol, str):
            raise TypeError("Symbol must be a string.")
        if not symbol.strip():
            raise ValueError("Symbol cannot be empty.")

        if not isinstance(price_basis, str):
            raise TypeError("Price basis must be a string.")
        if not price_basis.strip():
            raise ValueError("Price basis cannot be empty.")
        if not isinstance(as_of_date, date):
            raise TypeError("as_of_date must be a datetime.date.")

        if prices.empty:
            raise ValueError("SMA price series cannot be empty.")

        valid_prices = prices.replace(
            [float("inf"), float("-inf")],
            float("nan"),
        ).dropna()

        if len(valid_prices) < period:
            logger.warning(
                "Insufficient price history for SMA-%d on %s: "
                "found %d valid rows.",
                period,
                symbol,
                len(valid_prices),
            )
            return float("nan")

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
               valid_prices.rolling(window=period).mean().iloc[-1]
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
        value = float(
            valid_prices.rolling(window=period).mean().iloc[-1]
        )

        # Insert the calculated value and its expiration time into the cache.
        cache[cache_key] = (value, now + ttl_seconds)

        return value


    def calculate_adx(
        self,
        ohlc: pd.DataFrame,
        period: int,
        symbol: str,
        as_of_date: date,
        cache: MutableMapping[str, tuple[object, float]],
        ttl_seconds: int,
    ) -> dict[str, float]:
        """
        Calculate Wilder's ADX, positive DI, and negative DI.

        ADX measures the strength of a trend without determining its
        direction. Positive DI and negative DI provide directional context.

        Args:
            ohlc: Daily OHLC data with lowercase high, low, and close columns.
            period: Wilder smoothing period, normally 14.
            symbol: Instrument identifier used in the cache key.
            as_of_date: Market evaluation date.
            cache: Shared evaluation-scoped calculation cache.
            ttl_seconds: Cache lifetime; zero disables caching.

        Returns:
            Dictionary containing the latest ADX, +DI, and -DI values.

        Raises:
            TypeError: If the OHLC data or evaluation date has an invalid type.
            ValueError: If inputs are invalid or insufficient for calculation.
        """
        logger.debug(
            "Starting ADX calculation: symbol=%s, period=%d, as_of_date=%s.",
            symbol,
            period,
            as_of_date,
        )

        # ------------------------------------------------------------------
        # 1. Validate calculation parameters.
        # ------------------------------------------------------------------
        # Validate inputs before accessing market data or the shared cache.
        if not isinstance(period, int) or isinstance(period, bool):
            raise TypeError("ADX period must be an integer.")

        if period <= 0:
            raise ValueError("ADX period must be greater than zero.")
        if ttl_seconds < 0:
            raise ValueError("Cache TTL cannot be negative.")
        if not isinstance(symbol, str):
            raise TypeError("Symbol must be a string.")
        if not symbol.strip():
            raise ValueError("Symbol cannot be empty.")
        if not isinstance(as_of_date, date):
            raise TypeError("as_of_date must be a datetime.date.")
        if not isinstance(ohlc, pd.DataFrame):
            raise TypeError("OHLC data must be a pandas DataFrame.")

        required = {"high", "low", "close"}
        missing = required.difference(ohlc.columns)

        if missing:
            raise ValueError(
                f"OHLC data for {symbol} is missing columns: "
                f"{sorted(missing)}."
            )

        # ------------------------------------------------------------------
        # 2. Prepare and validate historical price data.
        # ------------------------------------------------------------------
        # ADX requires high, low, and close prices. Invalid rows are removed
        # so that missing observations do not contaminate the calculation.
        prices = ohlc[["high", "low", "close"]].copy()
        prices = prices.apply(pd.to_numeric, errors="coerce")
        prices = prices.replace(
            [float("inf"), float("-inf")],
            float("nan"),
        ).dropna()

        # Validate OHLC price consistency.
        if (prices[["high", "low", "close"]] <= 0).any().any():
            raise ValueError(
                f"OHLC prices for {symbol} must be positive."
            )

        if (prices["high"] < prices["low"]).any():
            raise ValueError(
                f"OHLC high cannot be lower than low for {symbol}."
            )

        # The initial ADX requires enough observations to calculate both
        # directional indicators and their subsequent smoothed DX values.
        minimum_rows = 2 * period

        if len(prices) < minimum_rows:
            raise ValueError(
                f"Insufficient OHLC history for {symbol}: "
                f"found {len(prices)} valid rows; "
                f"at least {minimum_rows} required."
            )

        logger.debug(
            "Prepared ADX input for %s: %d valid OHLC rows.",
            symbol,
            len(prices),
        )

        # ------------------------------------------------------------------
        # 3. Build a data-specific cache key.
        # ------------------------------------------------------------------
        # The fingerprint ensures that updated OHLC history produces a new
        # cache entry even when the symbol, period, and evaluation date match.
        fingerprint = hashlib.sha256(
            pd.util.hash_pandas_object(
                prices,
                index=True,
            ).values.tobytes()
        ).hexdigest()

        cache_key = (
            f"adx|{symbol}|{period}|{as_of_date.isoformat()}|{fingerprint}"
        )

        now = time.monotonic()

        # A zero TTL disables caching but does not disable the calculation.
        if ttl_seconds > 0:
            cached = cache.get(cache_key)

            if cached is not None:
                cached_values, expires_at = cached

                if now < expires_at:
                    logger.debug(
                        "ADX cache hit for %s, period=%d: "
                        "ADX=%.2f, +DI=%.2f, -DI=%.2f.",
                        symbol,
                        period,
                        cached_values["adx"],
                        cached_values["plus_di"],
                        cached_values["minus_di"],
                    )
                    return cached_values

                # Remove expired entries so the cache does not retain stale data.
                del cache[cache_key]

                logger.debug(
                    "Expired ADX cache entry removed for %s, period=%d.",
                    symbol,
                    period,
                )

        else:
            logger.debug(
                "ADX cache disabled for %s, period=%d.",
                symbol,
                period,
            )

        # ------------------------------------------------------------------
        # 4. Calculate True Range and directional movement.
        # ------------------------------------------------------------------
        # True Range captures the full daily price range, including gaps
        # between the previous close and the current high or low.
        high = prices["high"]
        low = prices["low"]
        close = prices["close"]

        previous_close = close.shift(1)

        true_range = pd.concat(
            [
                high - low,
                (high - previous_close).abs(),
                (low - previous_close).abs(),
            ],
            axis=1,
        ).max(axis=1)

        # Positive directional movement measures upward price expansion.
        # Negative directional movement measures downward price expansion.
        # Only the larger positive movement is retained for each day.
        upward_move = high.diff()
        downward_move = -low.diff()

        plus_dm = upward_move.where(
            (upward_move > downward_move) & (upward_move > 0),
            0.0,
        )

        minus_dm = downward_move.where(
            (downward_move > upward_move) & (downward_move > 0),
            0.0,
        )

        # ------------------------------------------------------------------
        # 5. Apply traditional Wilder smoothing.
        # ------------------------------------------------------------------
        # Wilder smoothing is not simply an exponential moving average
        # initialized from the first observation.
        #
        # The first smoothed value is the sum of the initial period.
        # Subsequent values use:
        #
        #   New = Previous - (Previous / period) + Current
        #
        # This preserves the traditional Wilder initialization and
        # produces results consistent with standard ADX calculations.

        def wilder_smooth(values: pd.Series) -> pd.Series:
            """
            Apply Wilder's smoothing with an initial period sum.

            Args:
                values: Raw True Range or directional movement values.

            Returns:
                Series containing Wilder-smoothed values.
            """
            smoothed = pd.Series(
                float("nan"),
                index=values.index,
                dtype=float,
            )

            if len(values) <= period:
                return smoothed

            # The first valid smoothed value is the sum of the first
            # period observations, beginning with the second price row.
            initial_value = values.iloc[1:period + 1].sum()
            smoothed.iloc[period] = initial_value

            # Apply Wilder's recursive smoothing to subsequent observations.
            for index in range(period + 1, len(values)):
                smoothed.iloc[index] = (
                    smoothed.iloc[index - 1]
                    - (smoothed.iloc[index - 1] / period)
                    + values.iloc[index]
                )

            return smoothed

        smoothed_tr = wilder_smooth(true_range)
        smoothed_plus = wilder_smooth(plus_dm)
        smoothed_minus = wilder_smooth(minus_dm)

        logger.debug(
            "Completed Wilder smoothing for %s using period %d.",
            symbol,
            period,
        )

        # ------------------------------------------------------------------
        # 6. Calculate Positive and Negative Directional Indicators.
        # ------------------------------------------------------------------
        # +DI and -DI normalize directional movement against True Range.
        # Their values indicate which direction has greater influence.
        #
        # These indicators provide directional context; ADX itself remains
        # an independent measure of trend strength.
        plus_di = (
            100 * smoothed_plus.div(smoothed_tr.where(smoothed_tr != 0))
        )
        minus_di = (
            100 * smoothed_minus.div(smoothed_tr.where(smoothed_tr != 0))
        )

        # A valid zero True Range represents a flat market, not missing data.
        zero_true_range = smoothed_tr.notna() & (smoothed_tr == 0)
        plus_di = plus_di.mask(zero_true_range, 0.0)
        minus_di = minus_di.mask(zero_true_range, 0.0)

        # ------------------------------------------------------------------
        # 7. Calculate the Directional Index (DX).
        # ------------------------------------------------------------------
        # DX measures the absolute difference between +DI and -DI
        # relative to their combined value.
        #
        # The absolute difference means DX measures directional dominance
        # without assigning bullish or bearish direction.
        di_sum = plus_di + minus_di

        dx = (
            100 * (plus_di - minus_di).abs().div(
                di_sum.where(di_sum != 0)
            )
        )

        # A valid observation with zero directional movement is a flat
        # market, so its DX is zero. Preserve unavailable initial values.
        dx = dx.mask(
            plus_di.notna() & minus_di.notna() & (di_sum == 0),
            0.0,
        )

        # ------------------------------------------------------------------
        # 8. Calculate Average Directional Index (ADX).
        # ------------------------------------------------------------------
        # The initial ADX is the arithmetic mean of the first period
        # valid DX observations.
        #
        # Subsequent ADX values use Wilder's recursive smoothing.
        adx_series = pd.Series(
            float("nan"),
            index=dx.index,
            dtype=float,
        )

        valid_dx = dx.dropna()

        if len(valid_dx) >= period:
            first_adx_position = dx.index.get_loc(valid_dx.index[period - 1])

            initial_adx = valid_dx.iloc[:period].mean()
            adx_series.iloc[first_adx_position] = initial_adx

            for index in range(first_adx_position + 1, len(dx)):
                if pd.notna(dx.iloc[index]):
                    adx_series.iloc[index] = (
                        (
                            adx_series.iloc[index - 1] * (period - 1)
                        )
                        + dx.iloc[index]
                    ) / period

        logger.debug(
            "Completed ADX calculation for %s: period=%d.",
            symbol,
            period,
        )


        # ------------------------------------------------------------------
        # 9. Validate and collect the latest indicator values.
        # ------------------------------------------------------------------
        values = {
            "adx": float(adx_series.iloc[-1]),
            "plus_di": float(plus_di.iloc[-1]),
            "minus_di": float(minus_di.iloc[-1]),
        }

        if not all(pd.notna(value) for value in values.values()):
            logger.warning(
                "ADX calculation produced invalid values for %s, "
                "period=%d: %s.",
                symbol,
                period,
                values,
            )
            raise ValueError(
                f"ADX calculation produced invalid values for {symbol}."
            )

        # ------------------------------------------------------------------
        # 10. Store the result in the shared calculation cache.
        # ------------------------------------------------------------------
        # All three values are stored together because they are derived
        # from the same OHLC history and smoothing period.
        if ttl_seconds > 0:
            cache[cache_key] = (values, now + ttl_seconds)

        logger.info(
            "ADX calculated for %s: period=%d, ADX=%.2f, "
            "+DI=%.2f, -DI=%.2f.",
            symbol,
            period,
            values["adx"],
            values["plus_di"],
            values["minus_di"],
        )

        return values

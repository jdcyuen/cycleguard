
import logging
import pandas as pd
from engine.regime.signals.base import MarketSignal


logger = logging.getLogger(__name__)

class TrendSignal(MarketSignal):

    """
    Evaluates broad-market trend using price relative to moving averages.
    """

    def __init__(self, config=None):
        self.config = config or {}

        inputs = self.config.get(
            "inputs",
            ["SPY"],
        )

        self.proxy = inputs[0]
        self.price_structure_config = self.config.get(
            "price_structure",
            {},
        )		

    @property
    def name(self) -> str:
        return "trend"

    def _analyze_swing_direction(self, swing_points: list[dict]) -> dict:
        """
        Analyze whether successive confirmed swing points are rising,
        falling, or mixed.
        """
        if len(swing_points) < 2:
            return {
                "direction": "insufficient_data",
                "rising_count": 0,
                "falling_count": 0,
                "comparison_count": 0,
            }

        rising_count: int = 0
        falling_count: int = 0

        for index in range(1, len(swing_points)):
            previous_price: float = float(
                swing_points[index - 1]["price"]
            )
            current_price: float = float(
                swing_points[index]["price"]
            )

            if current_price > previous_price:
                rising_count += 1
            elif current_price < previous_price:
                falling_count += 1

        comparison_count: int = len(swing_points) - 1

        unchanged_count: int = (
            comparison_count - rising_count - falling_count
        )

        if rising_count == comparison_count:
            direction: str = "rising"
        elif falling_count == comparison_count:
            direction = "falling"
        elif unchanged_count == comparison_count:
            direction = "unchanged"
        else:
            direction = "mixed"

        return {
            "direction": direction,
            "rising_count": rising_count,
            "falling_count": falling_count,
            "comparison_count": comparison_count,
        }
		
    def _calculate_directional_consistency(
        self,
        swing_points: list[dict],
    ) -> dict:
        """
        Calculate the percentage of successive swing comparisons
        that are rising or falling.
        """
        direction_analysis: dict = self._analyze_swing_direction(
            swing_points
        )

        comparison_count: int = direction_analysis["comparison_count"]

        if comparison_count == 0:
            return {
                "rising_pct": None,
                "falling_pct": None,
            }

        rising_pct: float = (
            direction_analysis["rising_count"]
            / comparison_count
            * 100
        )

        falling_pct: float = (
            direction_analysis["falling_count"]
            / comparison_count
            * 100
        )

        return {
            "rising_pct": rising_pct,
            "falling_pct": falling_pct,
        }
		
    def _score_swing_magnitude(
        self,
        magnitude: dict,
    ) -> float | None:
        """
        Convert swing magnitude classification into a 0-100 score.

        Very small: 10
        Small:      30
        Moderate:   50
        Large:      75
        Very large: 95
        """
        magnitude_scores: dict[str, float] = {
            "very_small": 10,
            "small": 30,
            "moderate": 50,
            "large": 75,
            "very_large": 95,
        }

        classification: str | None = magnitude.get(
            "classification"
        )

        if classification == "insufficient_data":
            return None

        if classification not in magnitude_scores:
            raise ValueError(
                "Invalid swing magnitude classification: "
                f"{classification!r}."
            )

        return magnitude_scores[classification]		

    def _calculate_directional_score(
        self,
        swing_points: list[dict],
    ) -> dict:
        """
        Convert directional consistency percentages into a 0-100 score.

        Rising:  50 + rising_pct / 2
        Falling: 50 - falling_pct / 2

        Mixed, unchanged, and insufficient sequences do not receive
        a directional score.
        """
        direction: str = self._classify_directional_consistency(
            swing_points
        )

        if direction not in ("rising", "falling"):
            return {
                "direction": direction,
                "score": None,
            }

        consistency: dict = self._calculate_directional_consistency(
            swing_points
        )

        if direction == "rising":
            score: float = (
                50 + consistency["rising_pct"] / 2
            )
        else:
            score = (
                50 - consistency["falling_pct"] / 2
            )

        return {
            "direction": direction,
            "score": score,
        }
		

    def _calculate_price_structure_score(
        self,
        directional: dict,
        magnitude: dict,
    ) -> float | None:
        """
        Amplify directional conviction according to swing magnitude.

        Formula:
            50 + (directional_score - 50) * (magnitude_score / 50)

        The final score is clamped to the 0-100 range.
        """
        directional_score: float | None = directional.get("score")

        if directional_score is None:
            return None

        magnitude_score: float | None = self._score_swing_magnitude(
            magnitude
        )

        if magnitude_score is None:
            return None

        score: float = (
            50
            + (directional_score - 50)
            * (magnitude_score / 50)
        )

        return max(0.0, min(100.0, score))
		
		
    def _classify_directional_consistency(
        self,
        swing_points: list[dict],
    ) -> str:
        """
        Classify swing direction using the configured consistency threshold.
        """
        direction: dict = self._analyze_swing_direction(swing_points)

        if direction["direction"] == "insufficient_data":
            return "insufficient_data"

        if direction["direction"] == "unchanged":
            return "unchanged"

        comparison_count: int = direction["comparison_count"]

        if comparison_count == 0:
            return "insufficient_data"

        rising_pct: float = (
            direction["rising_count"]
            / comparison_count
            * 100
        )

        falling_pct: float = (
            direction["falling_count"]
            / comparison_count
            * 100
        )

        threshold: int | float = self.price_structure_config.get(
            "directional_consistency_threshold",
            75,
        )

        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, (int, float))
            or not 0 < threshold <= 100
        ):
            raise ValueError(
                "Invalid Price Structure configuration: "
                "directional_consistency_threshold must be greater "
                f"than 0 and no greater than 100; received {threshold!r}."
            )

        if rising_pct >= threshold:
            return "rising"

        if falling_pct >= threshold:
            return "falling"

        return "mixed"

    def _classify_price_structure(
        self,
        swing_high_points: list[dict],
        swing_low_points: list[dict],
    ) -> str:
        """
        Classify Price Structure using threshold-based swing directions.

        Bullish: Both highs and lows are rising.
        Bearish: Both highs and lows are falling.
        Neutral: Both highs and lows are unchanged.
        Mixed: Directions conflict or are not established.
        Insufficient data: Either sequence cannot be evaluated.
        """
        high_direction: str = self._classify_directional_consistency(
            swing_high_points
        )

        low_direction: str = self._classify_directional_consistency(
            swing_low_points
        )

        if (
            high_direction == "insufficient_data"
            or low_direction == "insufficient_data"
        ):
            return "insufficient_data"

        if high_direction == "rising" and low_direction == "rising":
            return "bullish"

        if high_direction == "falling" and low_direction == "falling":
            return "bearish"

        if high_direction == "unchanged" and low_direction == "unchanged":
            return "neutral"

        return "mixed"

    def evaluate(self, data: dict, context=None) -> dict:
        """
        Evaluate broad-market trend using shared SMA calculations
        and confirmed price-structure evidence.

        SMA calculations use the evaluation-scoped CalculationService
        and cache supplied through EvaluationContext.
        """
        try:
            closes = data.get("closes")
            ohlc = data.get("ohlc")

            if context is None:
                raise ValueError(
                    "TrendSignal requires an EvaluationContext "
                    "for shared SMA calculations."
                )

            if not isinstance(closes, pd.DataFrame) or closes.empty:
                raise ValueError(
                    "TrendSignal requires non-empty closing-price history."
                )

            if self.proxy not in closes.columns:
                raise ValueError(
                    f"Trend instrument '{self.proxy}' is missing "
                    "from closing-price history."
                )

            prices = closes[self.proxy].dropna()

            if prices.empty:
                raise ValueError(
                    f"No valid closing prices available for {self.proxy}."
                )

            current = float(prices.iloc[-1])

            calculation_service = context.calculation_service
            cache = context.cache
            as_of_date = context.as_of_date
            sma_ttl = context.get_ttl_seconds("sma")

            # Calculate both moving averages through the shared service.
            dma50_value = calculation_service.calculate_sma(
                prices=prices,
                period=50,
                symbol=self.proxy,
                as_of_date=as_of_date,
                price_basis="close",
                cache=cache,
                ttl_seconds=sma_ttl,
            )

            dma200_value = calculation_service.calculate_sma(
                prices=prices,
                period=200,
                symbol=self.proxy,
                as_of_date=as_of_date,
                price_basis="close",
                cache=cache,
                ttl_seconds=sma_ttl,
            )

        except Exception:
            logger.exception(
                "TrendSignal failed to calculate moving averages."
            )
            raise
			
        # Use the OHLC data prepared by MarketPhaseDetector.
        # Missing OHLC data disables Price Structure analysis only.
        ohlc_data = ohlc

        logger.debug(
            "Trend SMA calculations completed: symbol=%s, "
            "current=%.4f, SMA50=%.4f, SMA200=%.4f.",
            self.proxy,
            current,
            dma50_value,
            dma200_value,
        )

        if min(dma50_value, dma200_value) <= current <= max(
            dma50_value,
            dma200_value,
        ):
            status = "neutral"
        elif current > max(dma50_value, dma200_value):
            status = "bullish"
        else:
            status = "bearish"


        # Price Structure Analysis
        price_structure_status: str = "insufficient_data"
        price_structure_score: float | None = None

        pivots: dict = {
            "swing_highs": [],
            "swing_lows": [],
        }

        if ohlc_data is not None:
            # Delegate pivot identification to the shared calculation service.
            # Pass this signal's YAML settings without changing shared state.
			# A pivot is a price point where the market temporarily changes direction. It helps identify the structure of an upward or downward trend.
			# There are two types:
            #      1. Swing high (pivot high). A swing high occurs when a trading day's high is higher than the highs of the surrounding trading days.
            # For example, using your intended five-day method:
            #      - The day's high must be higher than the highs of the five trading days before it.
            #      - It must also be higher than the highs of the five trading days after it.
            # That identifies a confirmed swing high.
            #
            #      2. Swing low (pivot low). A swing low occurs when a trading day's low is lower than the lows of the five trading days before and after it.
            #			
            pivots = calculation_service.calculate_pivots(
                ohlc=ohlc_data,
                price_structure_config=self.price_structure_config,
            )

            # Verify that enough swing points exist.
            if calculation_service.has_sufficient_swing_points(
				pivots=pivots,
				price_structure_config=self.price_structure_config,
			):
                # Price Structure classification:
                #
                # Value               Meaning
                # ------------------  ------------------------------------------
                # bullish             Both swing highs and lows have at least
                #                     75% rising movements.
                # bearish             Both swing highs and lows have at least
                #                     75% falling movements.
                # neutral             Both swing highs and lows are unchanged.
                # mixed               Highs and lows conflict, or neither
                #                     establishes direction at the 75% threshold.
                # insufficient_data  Either swing sequence cannot be evaluated.
                price_structure_status = self._classify_price_structure(
                    pivots["swing_highs"],
                    pivots["swing_lows"],
                )

                # Calculate a score only when both swing sequences agree
                # on an established bullish or bearish direction.
                if price_structure_status in ("bullish", "bearish"):
                    high_directional: dict = (
                        self._calculate_directional_score(
                            pivots["swing_highs"]
                        )
                    )
                    low_directional: dict = (
                        self._calculate_directional_score(
                            pivots["swing_lows"]
                        )
                    )

                    # Calculate swing magnitude through the shared
                    # calculation service for consistent structural analysis.
                    high_magnitude: dict = (
                        calculation_service.calculate_swing_magnitude(
                            swing_points=pivots["swing_highs"],
                            price_structure_config=self.price_structure_config,
                        )
                    )
                    low_magnitude: dict = (
                        calculation_service.calculate_swing_magnitude(
                            swing_points=pivots["swing_lows"],
                            price_structure_config=self.price_structure_config,
                        )
                    )

                    high_score: float | None = (
                        self._calculate_price_structure_score(
                            high_directional,
                            high_magnitude,
                        )
                    )
                    low_score: float | None = (
                        self._calculate_price_structure_score(
                            low_directional,
                            low_magnitude,
                        )
                    )

                    # Both swing sequences receive equal weight.
                    if high_score is not None and low_score is not None:
                        price_structure_score = (
                            high_score + low_score
                        ) / 2

            else:
                logger.info(
                    "Price Structure analysis unavailable: "
                    "insufficient confirmed swing points. "
                    "swing_highs=%d, swing_lows=%d.",
                    len(pivots["swing_highs"]),
                    len(pivots["swing_lows"]),
                )


        return {
            "status": status,
            "proxy": self.proxy,
            "value": current,
            "dma50": dma50_value,
            "dma200": dma200_value,
            "price_structure": {
                "status": price_structure_status,
				"score": price_structure_score,
                "swing_highs": pivots["swing_highs"],
                "swing_lows": pivots["swing_lows"],
            },			
            "evidence": {
                "raw_inputs": {
                    "current": current,
                },
                "calculated_values": {
                    "dma50": dma50_value,
                    "dma200": dma200_value,
                },
                "comparison": {
                    "proxy": self.proxy,
                    "current": current,
                    "sma50": dma50_value,
                    "sma200": dma200_value,
                    "status": status.upper(),
                },
                "rule": (
                    "Bullish when current price is above both the 50-day and 200-day SMAs; "
                    "neutral when price is between the 50-day and 200-day SMAs; "
                    "otherwise bearish."
                ),
                "why": (
                    f"{self.proxy} current price is {current}, "
                    f"50-day SMA is {dma50_value}, "
                    f"and 200-day SMA is {dma200_value}; "
                    f"price is {status} based on its position relative to both moving averages."
                ),
            },
        }
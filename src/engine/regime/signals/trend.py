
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
		

    def _identify_pivots(self, ohlc: pd.DataFrame) -> dict:
        """
        Identify confirmed pivot highs and lows from OHLC data.
		
	    A pivot is a point on a price chart where the market temporarily changes direction.
		
		A pivot high occurs when a day's high price is higher than the highs of the two trading days before it and the two trading days after it.
		A pivot low occurs when a day's low price is lower than the lows of the two trading days before and after it.

        A pivot must exceed the corresponding highs or lows of
        the configured number of trading days before and after it.

        Returns:
            dict: Confirmed swing highs and lows, including dates and prices.
        """
        empty_result: dict = {
            "swing_highs": [],
            "swing_lows": [],
        }

        try:
            # Read and validate configuration.
            pivot_days: int = self.price_structure_config.get(
                "pivot_days", 2
            )
            confirmation_days: int = self.price_structure_config.get(
                "confirmation_days", 2
            )
            lookback_days: int = self.price_structure_config.get(
                "lookback_days", 60
            )

            for name, value in {
                "pivot_days": pivot_days,
                "confirmation_days": confirmation_days,
                "lookback_days": lookback_days,
            }.items():
                if (
                    isinstance(value, bool)
                    or not isinstance(value, int)
                    or value < 1
                ):
                    raise ValueError(
                        f"Invalid Price Structure configuration: "
                        f"{name} must be a positive integer; received {value!r}."
                    )

            if ohlc is None or not isinstance(ohlc, pd.DataFrame):
                logger.warning(
                    "Price Structure pivot analysis skipped: "
                    "OHLC input is missing or invalid."
                )
                return empty_result

            if ohlc.empty:
                logger.warning(
                    "Price Structure pivot analysis skipped: "
                    "OHLC data is empty."
                )
                return empty_result

            required_columns: set[str] = {"high", "low"}

            if not required_columns.issubset(ohlc.columns):
                missing_columns: set[str] = (
                    required_columns - set(ohlc.columns)
                )
                logger.warning(
                    "Price Structure pivot analysis skipped: "
                    "missing OHLC columns %s.",
                    sorted(missing_columns),
                )
                return empty_result

            # Restrict analysis to the configured lookback period.
            data: pd.DataFrame = ohlc.tail(lookback_days).copy()

            data = data.dropna(subset=["high", "low"])

            if data.empty:
                logger.warning(
                    "Price Structure pivot analysis skipped: "
                    "no valid high/low observations."
                )
                return empty_result

            # A candidate needs sufficient observations on both sides.
            required_future_days: int = max(
                pivot_days,
                confirmation_days,
            )

            required_history: int = (
                pivot_days + required_future_days + 1
            )

            if len(data) < required_history:
                logger.warning(
                    "Insufficient OHLC history for pivot analysis: "
                    "available=%d, required=%d.",
                    len(data),
                    required_history,
                )
                return empty_result

            swing_highs: list[dict] = []
            swing_lows: list[dict] = []

            for index in range(
                pivot_days,
                len(data) - required_future_days,
            ):
                window: pd.DataFrame = data.iloc[
                    index - pivot_days:index + pivot_days + 1
                ]

                candidate: pd.Series = data.iloc[index]

                # Exclude the candidate position without relying on
                # index labels, which may not be unique.
                other_highs: pd.Series = pd.concat(
                    [
                        window["high"].iloc[:pivot_days],
                        window["high"].iloc[pivot_days + 1:],
                    ]
                )

                other_lows: pd.Series = pd.concat(
                    [
                        window["low"].iloc[:pivot_days],
                        window["low"].iloc[pivot_days + 1:],
                    ]
                )

                if candidate["high"] > other_highs.max():
                    swing_highs.append(
                        {
                            "date": data.index[index],
                            "price": float(candidate["high"]),
                        }
                    )

                if candidate["low"] < other_lows.min():
                    swing_lows.append(
                        {
                            "date": data.index[index],
                            "price": float(candidate["low"]),
                        }
                    )

            logger.debug(
                "Price Structure pivot analysis completed: "
                "observations=%d, swing_highs=%d, swing_lows=%d.",
                len(data),
                len(swing_highs),
                len(swing_lows),
            )

            return {
                "swing_highs": swing_highs,
                "swing_lows": swing_lows,
            }

        except Exception:
            logger.exception(
                "Unexpected error during Price Structure pivot analysis."
            )
            raise
	
    def _has_sufficient_swing_points(self, pivots: dict) -> bool:
        """
        Determine whether enough confirmed swing highs and lows
        are available for Price Structure analysis.
        """
        minimum_swing_points: int = self.price_structure_config.get(
            "minimum_swing_points",
            3,
        )

        if (
            isinstance(minimum_swing_points, bool)
            or not isinstance(minimum_swing_points, int)
            or minimum_swing_points < 1
        ):
            raise ValueError(
                "Invalid Price Structure configuration: "
                "minimum_swing_points must be a positive integer; "
                f"received {minimum_swing_points!r}."
            )

        swing_high_count: int = len(pivots.get("swing_highs", []))
        swing_low_count: int = len(pivots.get("swing_lows", []))

        return (
            swing_high_count >= minimum_swing_points
            and swing_low_count >= minimum_swing_points
        )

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

    def _calculate_swing_magnitude(
        self,
        swing_points: list[dict],
    ) -> dict:
        """
        Calculate average absolute percentage movement between
        successive confirmed swing points.

        Magnitude bands:
            Very small: < 0.5%
            Small:      0.5% to < 1.5%
            Moderate:   1.5% to < 3.0%
            Large:      3.0% to 5.0%
            Very large: > 5.0%
        """
        if not isinstance(swing_points, list):
            raise TypeError(
                "swing_points must be a list."
            )

        if len(swing_points) < 2:
            return {
                "average_magnitude_pct": None,
                "classification": "insufficient_data",
                "movement_count": 0,
            }

        percentage_changes: list[float] = []

        for previous, current in zip(
            swing_points,
            swing_points[1:],
        ):
            previous_price = previous.get("price")
            current_price = current.get("price")

            if (
                isinstance(previous_price, bool)
                or not isinstance(previous_price, (int, float))
                or isinstance(current_price, bool)
                or not isinstance(current_price, (int, float))
                or previous_price <= 0
                or current_price <= 0
            ):
                raise ValueError(
                    "Swing point prices must be positive numeric values."
                )

            percentage_change: float = abs(
                (current_price - previous_price)
                / previous_price
                * 100
            )

            percentage_changes.append(percentage_change)

        average_magnitude_pct: float = sum(
            percentage_changes
        ) / len(percentage_changes)

        if average_magnitude_pct < 0.5:
            classification = "very_small"
        elif average_magnitude_pct < 1.5:
            classification = "small"
        elif average_magnitude_pct < 3.0:
            classification = "moderate"
        elif average_magnitude_pct <= 5.0:
            classification = "large"
        else:
            classification = "very_large"

        return {
            "average_magnitude_pct": average_magnitude_pct,
            "classification": classification,
            "movement_count": len(percentage_changes),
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

    def evaluate(self, data: dict) -> dict:
        latest = data.get("latest")
        dma50_data = data.get("dma50")
        dma200_data = data.get("dma200")
        ohlc = data.get("ohlc")

        # Backward-compatible scalar input
        if latest is None:
            current = data["current"]
            dma50_value = data["dma50"]
            dma200_value = data["dma200"]
            ohlc_data = None

        # Normalized engine input
        else:
            current = latest[self.proxy]
            dma50_value = dma50_data[self.proxy]
            dma200_value = dma200_data[self.proxy]
            ohlc_data = ohlc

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
            pivots = self._identify_pivots(ohlc_data)

            # Verify that enough swing points exist.
            if self._has_sufficient_swing_points(pivots):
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

                    high_magnitude: dict = (
                        self._calculate_swing_magnitude(
                            pivots["swing_highs"]
                        )
                    )
                    low_magnitude: dict = (
                        self._calculate_swing_magnitude(
                            pivots["swing_lows"]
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
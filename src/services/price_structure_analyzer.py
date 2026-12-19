"""
Price Structure Analyzer.

Analyzes confirmed market swing highs and lows to identify
structural direction, consistency, and movement magnitude.

BoS and CHoCH analysis will also use the confirmed swing points
produced by this service.
"""

import logging

import pandas as pd


logger = logging.getLogger(__name__)


class PriceStructureAnalyzer:
    """Analyze confirmed price swings and market structure."""

    def __init__(self, config: dict | None = None) -> None:
        self.config: dict = config or {}
		

    def identify_pivots(self, ohlc: pd.DataFrame) -> dict:
        """
        Identify confirmed swing highs and swing lows from OHLC data.

        A swing high is a trading day whose high exceeds the highs
        of the configured number of trading days on both sides.

        A swing low is a trading day whose low is below the lows
        of the configured number of trading days on both sides.

        Only confirmed pivots are returned. The required future
        observations prevent the latest, unconfirmed price movement
        from being incorrectly treated as an established swing.

        Returns:
            dict: Confirmed swing highs and lows, each containing
                  its date and price.
        """
        # Provide a consistent empty result whenever pivot analysis
        # cannot be performed.
        empty_result: dict = {
            "swing_highs": [],
            "swing_lows": [],
        }

        try:
            # Read the pivot-analysis settings.
            # pivot_days determines how many trading days on each side
            # must be exceeded by a candidate high or low.
            pivot_days: int = self.config.get("pivot_days", 2)

            # confirmation_days determines how many future trading days
            # must be available before a candidate can be confirmed.
            confirmation_days: int = self.config.get(
                "confirmation_days", 2
            )

            # lookback_days limits the analysis to recent market behavior
            # rather than allowing old price swings to dominate the result.
            lookback_days: int = self.config.get("lookback_days", 60)

            # Validate configuration before using it in DataFrame slicing.
            # Boolean values are rejected even though bool is an int subtype.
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
                        f"{name} must be a positive integer; "
                        f"received {value!r}."
                    )

            # OHLC data is required to identify price extremes.
            if ohlc is None or not isinstance(ohlc, pd.DataFrame):
                logger.warning("Pivot analysis skipped: invalid OHLC input.")
                return empty_result

            if ohlc.empty:
                logger.warning("Pivot analysis skipped: OHLC data is empty.")
                return empty_result

            # Pivot identification requires both daily highs and lows.
            required_columns: set[str] = {"high", "low"}

            if not required_columns.issubset(ohlc.columns):
                missing_columns: set[str] = (
                    required_columns - set(ohlc.columns)
                )
                logger.warning(
                    "Pivot analysis skipped: missing OHLC columns %s.",
                    sorted(missing_columns),
                )
                return empty_result

            # Work with a copy so the original market-data DataFrame
            # is never modified by structural analysis.
            data: pd.DataFrame = ohlc.tail(lookback_days).copy()

            # Sort observations chronologically so pivot dates and
            # subsequent close-based structural breaks are evaluated
            # in the correct time order.
            data = data.sort_index()

            # BoS and CHoCH require closing prices to confirm a break.
            if "close" not in data.columns:
                logger.warning(
                    "Pivot analysis skipped: missing close column."
                )
                return empty_result

            # Remove incomplete OHLC observations before identifying pivots.
            data = data.dropna(subset=["high", "low", "close"])

            if data.empty:
                logger.warning("Pivot analysis skipped: no valid observations.")
                return empty_result

            # A candidate must have enough observations before and after it.
            # Use the larger setting because both pivot and confirmation
            # requirements must be satisfied.
            required_future_days: int = max(
                pivot_days,
                confirmation_days,
            )

            # Calculate the minimum history needed to evaluate one candidate.
            required_history: int = (
                pivot_days + required_future_days + 1
            )

            if len(data) < required_history:
                logger.warning(
                    "Insufficient OHLC history: available=%d, required=%d.",
                    len(data),
                    required_history,
                )
                return empty_result

            # Store confirmed swing highs and lows separately.
            swing_highs: list[dict] = []
            swing_lows: list[dict] = []

            # Examine each candidate that has sufficient observations
            # on both sides. The most recent unconfirmed observations
            # are deliberately excluded.
            for index in range(
                pivot_days,
                len(data) - required_future_days,
            ):
                # Build the comparison window surrounding the candidate.
                window: pd.DataFrame = data.iloc[
                    index - pivot_days:index + pivot_days + 1
                ]
                candidate: pd.Series = data.iloc[index]

                # Exclude the candidate itself when comparing price extremes.
                # This avoids allowing the candidate to satisfy its own test.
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

                # A swing high must be strictly higher than every
                # comparison high in the surrounding window.
                if candidate["high"] > other_highs.max():
                    swing_highs.append(
                        {
                            "date": data.index[index],
                            "price": float(candidate["high"]),
                        }
                    )

                # A swing low must be strictly lower than every
                # comparison low in the surrounding window.
                if candidate["low"] < other_lows.min():
                    swing_lows.append(
                        {
                            "date": data.index[index],
                            "price": float(candidate["low"]),
                        }
                    )

            # Record the number of observations and identified pivots
            # to help diagnose unexpected structural-analysis results.
            logger.debug(
                "Pivot analysis completed: observations=%d, "
                "swing_highs=%d, swing_lows=%d.",
                len(data),
                len(swing_highs),
                len(swing_lows),
            )

            return {
                "swing_highs": swing_highs,
                "swing_lows": swing_lows,
            }

        except Exception:
            # Preserve the original exception so callers can handle
            # evaluation failures rather than silently receiving bad data.
            logger.exception("Unexpected error during pivot analysis.")
            raise
			

    def has_sufficient_swing_points(self, pivots: dict) -> bool:
        """
        Determine whether enough confirmed swing highs and lows
        exist to perform reliable Price Structure analysis.

        Both sequences must meet the configured minimum. This prevents
        a conclusion based on an incomplete view of market structure.
        """
        # Read the minimum required number of confirmed highs and lows.
        minimum_swing_points: int = self.config.get(
            "minimum_swing_points",
            3,
        )

        # Reject invalid configuration rather than silently changing
        # the minimum required evidence.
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

        # Count confirmed highs and lows independently.
        swing_high_count: int = len(pivots.get("swing_highs", []))
        swing_low_count: int = len(pivots.get("swing_lows", []))

        # Require sufficient evidence from both sides of price structure.
        return (
            swing_high_count >= minimum_swing_points
            and swing_low_count >= minimum_swing_points
        )


    def analyze_swing_direction(self, swing_points: list[dict]) -> dict:
        """
        Determine whether successive confirmed swing prices are rising,
        falling, unchanged, or mixed.

        Each swing is compared with the immediately preceding swing.
        The result describes the direction of the selected swing sequence.
        """
        # At least two swing points are needed for a comparison.
        if len(swing_points) < 2:
            return {
                "direction": "insufficient_data",
                "rising_count": 0,
                "falling_count": 0,
                "comparison_count": 0,
            }

        rising_count: int = 0
        falling_count: int = 0

        # Compare each swing with the preceding confirmed swing.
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

        # Equal prices count as unchanged comparisons.
        comparison_count: int = len(swing_points) - 1
        unchanged_count: int = (
            comparison_count - rising_count - falling_count
        )

        # Classify the sequence only when all comparisons agree.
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
		
    def calculate_directional_consistency(
        self,
        swing_points: list[dict],
    ) -> dict:
        """
        Calculate the percentage of successive swing comparisons
        that are rising or falling.
        """
        try:
            direction_analysis: dict = self.analyze_swing_direction(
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

            logger.debug(
                "Directional consistency calculated: "
                "rising=%.2f%%, falling=%.2f%%",
                rising_pct,
                falling_pct,
            )

            return {
                "rising_pct": rising_pct,
                "falling_pct": falling_pct,
            }

        except (KeyError, TypeError, ValueError):
            logger.exception(
                "Failed to calculate directional consistency."
            )
            raise
			
    def calculate_swing_magnitude(
        self,
        swing_points: list[dict],
    ) -> dict:
        """
        Calculate the average absolute percentage movement between
        successive confirmed swing points.

        This measures how far price moves between swings, regardless
        of whether the movement is upward or downward.

        Magnitude bands:
            Very small: < 0.5%
            Small:      0.5% to < 1.5%
            Moderate:   1.5% to < 3.0%
            Large:      3.0% to 5.0%
            Very large: > 5.0%
        """
        try:
            # Confirm that the input is a list of swing-point records.
            if not isinstance(swing_points, list):
                raise TypeError("swing_points must be a list.")

            # Two points are required to calculate at least one movement.
            if len(swing_points) < 2:
                return {
                    "average_magnitude_pct": None,
                    "classification": "insufficient_data",
                    "movement_count": 0,
                }

            percentage_changes: list[float] = []

            # Compare each confirmed swing with the next chronological swing.
            # This measures the percentage distance between consecutive swings.
            for previous, current in zip(
                swing_points,
                swing_points[1:],
            ):
                previous_price = previous.get("price")
                current_price = current.get("price")

                # Prices must be positive numbers. Reject booleans explicitly
                # because Python treats True and False as integers.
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

                # Calculate the percentage change relative to the earlier
                # swing. Absolute value measures movement size, not direction.
                percentage_change: float = abs(
                    (current_price - previous_price)
                    / previous_price
                    * 100
                )

                percentage_changes.append(percentage_change)

            # Average the individual swing movements to obtain one
            # representative magnitude measurement for the structure.
            average_magnitude_pct: float = (
                sum(percentage_changes) / len(percentage_changes)
            )

            # Classify the average movement using fixed percentage bands.
            # Larger values indicate more substantial price movement.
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

            # Record the result for diagnostics without producing
            # unnecessary log output during normal operation.
            logger.debug(
                "Swing magnitude calculated: average=%.3f%%, "
                "classification=%s, movements=%d",
                average_magnitude_pct,
                classification,
                len(percentage_changes),
            )

            return {
                "average_magnitude_pct": average_magnitude_pct,
                "classification": classification,
                "movement_count": len(percentage_changes),
            }

        except (TypeError, ValueError, KeyError):
            # Log the original exception and let the caller handle it.
            logger.exception("Failed to calculate swing magnitude.")
            raise
			
    def classify_directional_consistency(
        self,
        swing_points: list[dict],
    ) -> str:
        """
        Classify swing direction using the configured consistency threshold.

        A rising or falling classification requires the specified percentage
        of successive swing comparisons to agree on that direction.
        """
        try:
            # Count how many successive swings are rising or falling.
            direction: dict = self.analyze_swing_direction(swing_points)

            # Not enough swing points means direction cannot be established.
            if direction["direction"] == "insufficient_data":
                return "insufficient_data"

            # Equal swing prices provide no directional evidence.
            if direction["direction"] == "unchanged":
                return "unchanged"

            comparison_count: int = direction["comparison_count"]

            if comparison_count == 0:
                return "insufficient_data"

            # Convert directional counts into percentages so the threshold
            # works consistently regardless of the number of swing points.
            rising_pct: float = (
                direction["rising_count"] / comparison_count * 100
            )
            falling_pct: float = (
                direction["falling_count"] / comparison_count * 100
            )

            # Read the required directional agreement from the YAML config.
            # Default to 75% when no threshold is explicitly configured.
            threshold: int | float = self.config.get(
                "directional_consistency_threshold",
                75,
            )

            # Reject invalid thresholds rather than silently misclassifying
            # market structure.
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

            # Classify the direction only when it meets the required
            # percentage of rising or falling comparisons.
            if rising_pct >= threshold:
                classification = "rising"
            elif falling_pct >= threshold:
                classification = "falling"
            else:
                classification = "mixed"

            logger.debug(
                "Directional consistency classified: %s "
                "(rising=%.2f%%, falling=%.2f%%, threshold=%.2f%%)",
                classification,
                rising_pct,
                falling_pct,
                threshold,
            )

            return classification

        except (KeyError, TypeError, ValueError):
            logger.exception(
                "Failed to classify directional consistency."
            )
            raise

    def classify_price_structure(
        self,
        swing_high_points: list[dict],
        swing_low_points: list[dict],
    ) -> str:
        """
        Classify overall price structure using confirmed swing highs and lows.

        Bullish: Both highs and lows are rising.
        Bearish: Both highs and lows are falling.
        Neutral: Both highs and lows are unchanged.
        Mixed: Directions conflict or are not established.
        Insufficient data: Either sequence cannot be evaluated.
        """
        try:
            # Evaluate highs and lows independently. Both must agree
            # before the overall structure receives a directional label.
            high_direction: str = self.classify_directional_consistency(
                swing_high_points
            )

            low_direction: str = self.classify_directional_consistency(
                swing_low_points
            )

            # One incomplete sequence prevents a reliable overall
            # structural classification.
            if (
                high_direction == "insufficient_data"
                or low_direction == "insufficient_data"
            ):
                return "insufficient_data"

            # Rising highs and rising lows indicate bullish structure.
            if high_direction == "rising" and low_direction == "rising":
                classification = "bullish"

            # Falling highs and falling lows indicate bearish structure.
            elif high_direction == "falling" and low_direction == "falling":
                classification = "bearish"

            # Unchanged highs and lows indicate a sideways structure.
            elif high_direction == "unchanged" and low_direction == "unchanged":
                classification = "neutral"

            # Conflicting directions indicate mixed structure.
            else:
                classification = "mixed"

            logger.debug(
                "Price structure classified: %s (highs=%s, lows=%s)",
                classification,
                high_direction,
                low_direction,
            )

            return classification

        except (KeyError, TypeError, ValueError):
            logger.exception("Failed to classify price structure.")
            raise			
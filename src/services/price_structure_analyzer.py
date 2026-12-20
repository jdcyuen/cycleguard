"""
Price Structure Analyzer.

Analyzes confirmed market swing highs and lows to identify
structural direction, directional consistency, and movement magnitude.

Also detects Break of Structure (BoS) and Change of Character (CHoCH)
events using confirmed swing points and chronological closing prices.
"""

import logging
import math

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
            dict: Confirmed swing highs and lows. Each pivot contains
                  its date, price, and confirmation_date. The confirmation
                  date identifies when sufficient future observations
                  became available to confirm the pivot.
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

            # Sort observations chronologically before selecting the
            # lookback window. This ensures the analysis uses the most
            # recent observations, regardless of the input row order.
            # Work with a copy so the original DataFrame is not modified.
            data: pd.DataFrame = (
                ohlc.sort_index().tail(lookback_days).copy()
            )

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
                            "confirmation_date": data.index[
                                index + required_future_days
                            ],
                        }
                    )

                # A swing low must be strictly lower than every
                # comparison low in the surrounding window.
                if candidate["low"] < other_lows.min():
                    swing_lows.append(
                        {
                            "date": data.index[index],
                            "price": float(candidate["low"]),
                            "confirmation_date": data.index[
                                index + required_future_days
                            ],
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
        Mixed: High and low directions conflict, or one or both sequences fail to meet the directional-consistency threshold.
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

    def detect_price_structure_breaks(
        self,
        ohlc: pd.DataFrame,
        pivots: dict,
        price_structure: str,
    ) -> dict:
        """
        Detect the latest Break of Structure (BoS) and Change of
        Character (CHoCH) through chronological structural analysis.

        Parameters:
            ohlc (pd.DataFrame):
                Chronological OHLC observations containing a close column.
            pivots (dict):
                Swing highs and lows returned by identify_pivots().
                Each pivot must contain date, price, and confirmation_date.
            price_structure (str):
                Current structural classification supplied by the caller.
                Used only to validate the final historically established
                direction. Historical events are classified independently.

        Returns:
            dict:
                Separate latest BoS and CHoCH events. Each event contains:
                direction, broken level, pivot date, break date, and close.
                Events are None when no qualifying break is detected.

        Notes:
            - A pivot cannot be used before its confirmation_date.
            - Historical structure is evaluated chronologically.
            - Initial direction requires sufficient confirmed swing highs
              and lows to establish bullish or bearish structure.
            - A break against the established direction creates a CHoCH
              and moves the detector into transition.
            - No BoS or CHoCH events are classified during transition.
            - A new direction requires sufficient post-CHoCH swing points.
            - BoS and CHoCH detection resume on the next observation
              after the new direction is established.
            - Breaks require closing-price crossings, not intraday wicks.
            - Remaining beyond a level does not create repeated events.
            - The supplied current structure does not classify past events.

        Raises:
            TypeError: If supplied data structures have invalid types.
            ValueError: If pivot records or closing prices are invalid.
        """
        empty_result: dict = {
            "bos": None,
            "choch": None,
        }

        try:
            # Validate the supplied current structure.
            # Historical events will be classified chronologically rather
            # than using today's structural classification.
            if not isinstance(price_structure, str):
                raise TypeError("price_structure must be a string.")

            if price_structure not in {
                "bullish",
                "bearish",
                "neutral",
                "mixed",
                "insufficient_data",
            }:
                raise ValueError(
                    f"Unsupported price_structure: {price_structure!r}."
                )

            # Validate the market-data and pivot inputs.
            if not isinstance(ohlc, pd.DataFrame):
                raise TypeError("ohlc must be a pandas DataFrame.")

            if not isinstance(pivots, dict):
                raise TypeError("pivots must be a dictionary.")

            if ohlc.empty or "close" not in ohlc.columns:
                logger.warning(
                    "Structure-break analysis skipped: "
                    "OHLC data is empty or missing close prices."
                )
                return empty_result

            # Retrieve the two confirmed pivot sequences.
            swing_highs: list[dict] = pivots.get("swing_highs", [])
            swing_lows: list[dict] = pivots.get("swing_lows", [])

            if not isinstance(swing_highs, list) or not isinstance(
                swing_lows, list
            ):
                raise TypeError("Swing highs and lows must be lists.")

            # Prepare closing prices in chronological order.
            data: pd.DataFrame = ohlc[["close"]].copy().sort_index()
            data["close"] = pd.to_numeric(
                data["close"],
                errors="coerce",
            )
            data = data.dropna(subset=["close"])

            if data.empty:
                logger.warning(
                    "Structure-break analysis skipped: "
                    "no valid closing prices."
                )
                return empty_result

            # Reject infinite or otherwise invalid closing prices.
            if not all(
                math.isfinite(float(value))
                for value in data["close"]
            ):
                raise ValueError(
                    "Closing prices must contain finite numeric values."
                )

            # Validate and normalize pivot records.
            # Sorting by confirmation date ensures that a pivot is not
            # available to the analysis before sufficient data confirms it.
            def prepare_pivots(
                swing_points: list[dict],
            ) -> list[dict]:
                """
                Validate pivot records and sort them by availability.

                Pivots are sorted by confirmation_date first and pivot date
                second so they can be activated in the order they become
                available to the chronological analysis.

                Parameters:
                    swing_points (list[dict]): Confirmed swing records.

                Returns:
                    list[dict]: Validated records sorted by confirmation date.

                Raises:
                    TypeError: If a pivot record is not a dictionary.
                    ValueError: If required fields or values are invalid.
                """
                prepared: list[dict] = []

                for pivot in swing_points:
                    if not isinstance(pivot, dict):
                        raise TypeError(
                            "Each swing point must be a dictionary."
                        )

                    if not {
                        "date",
                        "price",
                        "confirmation_date",
                    }.issubset(pivot):
                        raise ValueError(
                            "Each pivot must contain date, price, "
                            "and confirmation_date."
                        )

                    price = pivot["price"]

                    if (
                        isinstance(price, bool)
                        or not isinstance(price, (int, float))
                        or not math.isfinite(float(price))
                        or price <= 0
                    ):
                        raise ValueError(
                            "Pivot prices must be positive finite numbers."
                        )

                    pivot_date = pd.Timestamp(pivot["date"])
                    confirmation_date = pd.Timestamp(
                        pivot["confirmation_date"]
                    )

                    if confirmation_date < pivot_date:
                        raise ValueError(
                            "Pivot confirmation_date cannot precede "
                            "the pivot date."
                        )

                    prepared.append(
                        {
                            "date": pivot_date,
                            "price": float(price),
                            "confirmation_date": confirmation_date,
                        }
                    )

                return sorted(
                    prepared,
                    key=lambda item: (
                        item["confirmation_date"],
                        item["date"],
                    ),
                )

            prepared_highs: list[dict] = prepare_pivots(swing_highs)
            prepared_lows: list[dict] = prepare_pivots(swing_lows)

            # Track all pivots confirmed as the analysis progresses.
            # These sequences establish historical structural direction.
            confirmed_highs: list[dict] = []
            confirmed_lows: list[dict] = []

            # Track the latest confirmed pivot levels for break detection.
            latest_high: dict | None = None
            latest_low: dict | None = None

            # Track the established historical direction.
            # A CHoCH moves the state to transition until a new direction
            # is established from subsequent confirmed pivots.
            structural_direction: str | None = None
            previous_structural_direction: str | None = None
            transition_date: pd.Timestamp | None = None

            high_index: int = 0
            low_index: int = 0

            # Keep the most recent event of each type independently.
            latest_bos: dict | None = None
            latest_choch: dict | None = None

            previous_close: float | None = None

            # Evaluate each observation chronologically.
            for current_date, row in data.iterrows():
                current_close: float = float(row["close"])

                # Activate swing highs only after their confirmation date.
                while (
                    high_index < len(prepared_highs)
                    and prepared_highs[high_index]["confirmation_date"]
                    <= current_date
                ):
                    candidate: dict = prepared_highs[high_index]

                    if (
                        latest_high is None
                        or candidate["date"] >= latest_high["date"]
                    ):
                        latest_high = candidate

                    confirmed_highs.append(candidate)
                    high_index += 1

                # Activate swing lows only after their confirmation date.
                while (
                    low_index < len(prepared_lows)
                    and prepared_lows[low_index]["confirmation_date"]
                    <= current_date
                ):
                    candidate = prepared_lows[low_index]

                    if (
                        latest_low is None
                        or candidate["date"] >= latest_low["date"]
                    ):
                        latest_low = candidate

                    confirmed_lows.append(candidate)
                    low_index += 1

                # Track whether a new direction is established on this
                # observation. Suppress break detection until the next one.
                structure_reestablished_today: bool = False

                # Establish the initial direction or confirm a new direction
                # after CHoCH using only pivots formed after the transition.
                #
                # Pivot activation is based on confirmation_date, but
                # structural classification must compare swings in the
                # order they actually occurred.
                if transition_date is None:
                    structure_highs = confirmed_highs.copy()
                    structure_lows = confirmed_lows.copy()
                else:
                    structure_highs = [
                        pivot for pivot in confirmed_highs
                        if pivot["date"] > transition_date
                    ]
                    structure_lows = [
                        pivot for pivot in confirmed_lows
                        if pivot["date"] > transition_date
                    ]

                # Classification requires chronological pivot-date order.
                structure_highs.sort(key=lambda pivot: pivot["date"])
                structure_lows.sort(key=lambda pivot: pivot["date"])

                structure_pivots = {
                    "swing_highs": structure_highs,
                    "swing_lows": structure_lows,
                }

                # Establish the initial direction only once.
                # After CHoCH, evaluate only the new post-transition pivots.
                should_classify = (
                    structural_direction is None
                    or transition_date is not None
                )

                if (
                    should_classify
                    and self.has_sufficient_swing_points(structure_pivots)
                ):
                    detected_structure = self.classify_price_structure(
                        structure_highs,
                        structure_lows,
                    )

                    if detected_structure in {"bullish", "bearish"}:
                        if transition_date is None:
                            structural_direction = detected_structure

                            logger.info(
                                "Initial price structure established: "
                                "direction=%s, date=%s.",
                                structural_direction,
                                current_date,
                            )

                        elif (
                            detected_structure
                            != previous_structural_direction
                        ):
                            structural_direction = detected_structure
                            transition_date = None
                            structure_reestablished_today = True

                            # Reset active break levels to the latest
                            # confirmed pivots in the newly established
                            # structure. Subsequent BoS and CHoCH events
                            # must use these new structural reference levels.
                            latest_high = max(
                                structure_highs,
                                key=lambda pivot: pivot["date"],
                            )
                            latest_low = max(
                                structure_lows,
                                key=lambda pivot: pivot["date"],
                            )

                            logger.info(
                                "New price structure established: "
                                "direction=%s, date=%s.",
                                structural_direction,
                                current_date,
                            )

                # Detect breaks only while a directional structure is
                # established. Suppress events during transition and on
                # the observation when a new direction is established.
                if (
                    previous_close is not None
                    and transition_date is None
                    and not structure_reestablished_today
                    and structural_direction in {"bullish", "bearish"}
                ):
                    if structural_direction == "bullish":

                        # Bullish BoS: close crosses above the latest
                        # confirmed swing high.
                        if (
                            latest_high is not None
                            and previous_close <= latest_high["price"]
                            and current_close > latest_high["price"]
                        ):
                            latest_bos = {
                                "direction": "bullish",
                                "level": latest_high["price"],
                                "pivot_date": latest_high["date"],
                                "break_date": current_date,
                                "close": current_close,
                            }

                        # Bullish CHoCH: close crosses below the latest
                        # confirmed swing low.
                        elif (
                            latest_low is not None
                            and previous_close >= latest_low["price"]
                            and current_close < latest_low["price"]
                        ):
                            latest_choch = {
                                "direction": "bearish",
                                "level": latest_low["price"],
                                "pivot_date": latest_low["date"],
                                "break_date": current_date,
                                "close": current_close,
                            }

                            previous_structural_direction = (
                                structural_direction
                            )
                            structural_direction = None
                            transition_date = current_date

                            logger.info(
                                "Bullish structure changed to transition: "
                                "break_date=%s, broken_level=%s.",
                                current_date,
                                latest_low["price"],
                            )

                    else:

                        # Bearish BoS: close crosses below the latest
                        # confirmed swing low.
                        if (
                            latest_low is not None
                            and previous_close >= latest_low["price"]
                            and current_close < latest_low["price"]
                        ):
                            latest_bos = {
                                "direction": "bearish",
                                "level": latest_low["price"],
                                "pivot_date": latest_low["date"],
                                "break_date": current_date,
                                "close": current_close,
                            }

                        # Bearish CHoCH: close crosses above the latest
                        # confirmed swing high.
                        elif (
                            latest_high is not None
                            and previous_close <= latest_high["price"]
                            and current_close > latest_high["price"]
                        ):
                            latest_choch = {
                                "direction": "bullish",
                                "level": latest_high["price"],
                                "pivot_date": latest_high["date"],
                                "break_date": current_date,
                                "close": current_close,
                            }

                            previous_structural_direction = (
                                structural_direction
                            )
                            structural_direction = None
                            transition_date = current_date

                            logger.info(
                                "Bearish structure changed to transition: "
                                "break_date=%s, broken_level=%s.",
                                current_date,
                                latest_high["price"],
                            )

                previous_close = current_close

            # Compare the final historically established direction with
            # the caller's current structural classification.
            # This preserves the supplied price_structure for validation
            # while keeping historical event classification independent
            # of today's classification.
            if (
                structural_direction in {"bullish", "bearish"}
                and price_structure in {"bullish", "bearish"}
                and structural_direction != price_structure
            ):
                logger.warning(
                    "Historical structure direction disagrees with "
                    "current price structure: historical=%s, current=%s.",
                    structural_direction,
                    price_structure,
                )

            logger.debug(
                "Structure-break analysis completed: "
                "current_structure=%s, historical_structure=%s, "
                "bos_detected=%s, choch_detected=%s.",
                price_structure,
                structural_direction or "transition",
                latest_bos is not None,
                latest_choch is not None,
            )

            return {
                "bos": latest_bos,
                "choch": latest_choch,
            }

        except (TypeError, ValueError, KeyError):
            logger.exception(
                "Failed to detect price structure breaks."
            )
            raise

        except Exception:
            logger.exception(
                "Unexpected error during structure-break analysis."
            )
            raise
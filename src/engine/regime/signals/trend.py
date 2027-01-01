

import logging
import math

import pandas as pd

from engine.regime.signals.base import MarketSignal
from services.calculation_service import CalculationService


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
        self.adx_config = self.config.get(
            "adx",
            {},
        )
        self.scoring_config: dict = self.config.get(
            "scoring",
            {},
        )
        if "scoring" in self.config:
            self._validate_scoring_config()

    # ------------------------------------------------------------------
    # VALIDATE TREND SCORING CONFIGURATION
    # ------------------------------------------------------------------
    def _validate_scoring_config(self) -> None:
        """
        Validate the configured Trend component weights.

        The numerical weights must originate from the signal configuration
        loaded from trend.yaml. TrendSignal does not define default weights.

        Raises:
            ValueError: If a required component is missing, a weight is
                invalid, or the component weights do not sum to 1.0.
            Exception: Re-raises unexpected validation errors after logging.
        """
        try:
            components: dict | None = self.scoring_config.get(
                "components"
            )

            # These identifiers represent the required Trend calculations,
            # not their numerical weights.
            required_components: tuple[str, ...] = (
                "moving_averages",
                "price_structure",
                "adx",
            )

            # All three component definitions must be available.
            if not isinstance(components, dict):
                raise ValueError(
                    "Trend scoring requires a components dictionary."
                )

            weights: list[float] = []

            for component in required_components:
                settings = components.get(component)

                # Reject missing or malformed component definitions.
                if not isinstance(settings, dict):
                    raise ValueError(
                        f"Missing Trend scoring component: "
                        f"{component}."
                    )

                weight = settings.get("weight")

                # Reject non-numeric, negative, and non-finite weights.
                # Booleans are excluded because Python treats them as integers.
                if (
                    isinstance(weight, bool)
                    or not isinstance(weight, (int, float))
                    or not math.isfinite(weight)
                    or weight < 0
                ):
                    raise ValueError(
                        f"Invalid Trend scoring weight for "
                        f"{component}: {weight!r}."
                    )

                weights.append(weight)

                # Validate individual rule weights when configured.
                rules: dict | None = settings.get("rules")

                if rules is not None:
                    if not isinstance(rules, dict) or not rules:
                        raise ValueError(
                            f"Invalid Trend scoring rules for {component}."
                        )

                    rule_weights: list[float] = []

                    for rule_name, rule_settings in rules.items():
                        if not isinstance(rule_settings, dict):
                            raise ValueError(
                                f"Invalid Trend scoring rule: {rule_name}."
                            )

                        rule_weight = rule_settings.get("weight")

                        if (
                            isinstance(rule_weight, bool)
                            or not isinstance(rule_weight, (int, float))
                            or not math.isfinite(rule_weight)
                            or rule_weight < 0
                        ):
                            raise ValueError(
                                f"Invalid Trend scoring rule weight "
                                f"for {component}.{rule_name}: {rule_weight!r}."
                            )

                        rule_weights.append(rule_weight)

                        logger.debug(
                            "Trend scoring rule validated: "
                            "component=%s, rule=%s, weight=%.4f.",
                            component,
                            rule_name,
                            rule_weight,
                        )

                    total_rule_weight: float = sum(rule_weights)

                    if not math.isclose(
                        total_rule_weight,
                        1.0,
                        rel_tol=0.0,
                        abs_tol=1e-9,
                    ):
                        raise ValueError(
                            f"Trend scoring rule weights for {component} "
                            f"must sum to 1.0; received {total_rule_weight:.6f}."
                        )

                logger.debug(
                    "Trend scoring component validated: "
                    "component=%s, weight=%.4f.",
                    component,
                    weight,
                )

            # A complete weighted score requires weights totaling 100%.
            # Allow only a negligible floating-point rounding tolerance.
            total_weight: float = sum(weights)

            if not math.isclose(
                total_weight,
                1.0,
                rel_tol=0.0,
                abs_tol=1e-9,
            ):
                raise ValueError(
                    "Trend scoring component weights must sum to 1.0; "
                    f"received {total_weight:.6f}."
                )

            logger.debug(
                "Trend scoring configuration validated successfully: "
                "components=%d, total_weight=%.4f.",
                len(required_components),
                total_weight,
            )

        except Exception:
            logger.exception(
                "TrendSignal failed to validate scoring configuration."
            )
            raise

    def _score_price_vs_sma200(
        self,
        percentage_difference: float,
    ) -> float:
        """
        Score current price relative to its 200-day SMA using YAML rules.

        Args:
            percentage_difference: Percentage distance between current
                price and the 200-day SMA.

        Returns:
            float: Configured score from 0 to 100.

        Raises:
            ValueError: If the percentage or scoring configuration is invalid.
            Exception: Re-raises unexpected errors after logging.
        """
        try:
            if (
                isinstance(percentage_difference, bool)
                or not isinstance(percentage_difference, (int, float))
                or not math.isfinite(percentage_difference)
            ):
                raise ValueError(
                    "Price vs SMA200 percentage must be a finite number."
                )

            rule_config = (
                self.scoring_config["components"]
                ["moving_averages"]["rules"]["price_vs_sma200"]
            )

            thresholds = rule_config["thresholds"]
            scores = rule_config["scores"]

            if percentage_difference < thresholds["strongly_bearish"]:
                classification = "strongly_bearish"
            elif percentage_difference < thresholds["bearish"]:
                classification = "bearish"
            elif percentage_difference <= thresholds["bullish"]:
                classification = "neutral"
            elif percentage_difference <= thresholds["strongly_bullish"]:
                classification = "bullish"
            else:
                classification = "strongly_bullish"

            score = float(scores[classification])

            logger.debug(
                "TrendSignal Price vs SMA200 scored: "
                "percentage=%.2f, classification=%s, score=%.2f.",
                percentage_difference,
                classification,
                score,
            )

            return score

        except Exception:
            logger.exception(
                "TrendSignal failed to score Price vs SMA200."
            )
            raise

    @property
    def name(self) -> str:
        return "trend"


    # ------------------------------------------------------------------
    # SCORE SWING MAGNITUDE
    # ------------------------------------------------------------------
    def _score_swing_magnitude(
        self,
        magnitude: dict,
    ) -> float | None:
        """
        Convert a swing-magnitude classification into a numerical score.

        Args:
            magnitude: Dictionary returned by CalculationService containing
                the swing-magnitude classification and supporting measurements.

        Returns:
            float | None: Numerical score from 10 to 95, or None when
                the magnitude data is insufficient.

        Raises:
            ValueError: If the magnitude classification is not recognized.
            Exception: Re-raises unexpected errors after logging them.
        """
        try:
            magnitude_scores: dict[str, float] = {
                "very_small": 10,
                "small": 30,
                "moderate": 50,
                "large": 75,
                "very_large": 95,
            }

            classification: str | None = magnitude.get("classification")

            # Insufficient data cannot produce a meaningful magnitude score.
            if classification == "insufficient_data":
                return None

            # Reject unexpected classifications rather than silently
            # assigning an incorrect score.
            if classification not in magnitude_scores:
                raise ValueError(
                    "Invalid swing magnitude classification: "
                    f"{classification!r}."
                )

            score: float = magnitude_scores[classification]

            logger.debug(
                "TrendSignal swing magnitude scored: "
                "classification=%s, score=%.2f.",
                classification,
                score,
            )

            return score

        except Exception:
            logger.exception(
                "TrendSignal failed to score swing magnitude."
            )
            raise

    # ------------------------------------------------------------------
    # CALCULATE DIRECTIONAL SCORE
    # ------------------------------------------------------------------
    def _calculate_directional_score(
        self,
        swing_points: list[dict],
        calculation_service: CalculationService,
    ) -> dict:
        """
        Calculate a directional score using shared calculation services.

        Args:
            swing_points: List of confirmed swing-point dictionaries used
                to evaluate the direction and consistency of price movement.
            calculation_service: Shared CalculationService instance responsible
                for classifying direction and calculating consistency percentages.

        Returns:
            dict: Contains:
                - direction (str): Classified direction of price movement.
                - score (float | None): Directional score from 0 to 100,
                  or None when the direction cannot be scored.

        Raises:
            Exception: Re-raises unexpected calculation errors after logging.
        """
        try:
            # Ask the shared service to classify the confirmed swing sequence.
            direction: str = (
                calculation_service.classify_directional_consistency(
                    swing_points=swing_points,
                    price_structure_config=self.price_structure_config,
                )
            )

            # Mixed, unchanged, or insufficient sequences do not receive
            # a directional score because there is no established direction.
            if direction not in ("rising", "falling"):
                logger.debug(
                    "TrendSignal directional score unavailable: "
                    "direction=%s.",
                    direction,
                )

                return {
                    "direction": direction,
                    "score": None,
                }

            # Retrieve the directional percentages from the shared service.
            consistency: dict = (
                calculation_service.calculate_directional_consistency(
                    swing_points=swing_points,
                    price_structure_config=self.price_structure_config,
                )
            )

            # Apply the TrendSignal-specific scoring formula.
            if direction == "rising":
                percentage: float | None = consistency["rising_pct"]

                score: float | None = (
                    50 + percentage / 2
                    if percentage is not None
                    else None
                )
            else:
                percentage = consistency["falling_pct"]

                score = (
                    50 - percentage / 2
                    if percentage is not None
                    else None
                )

            logger.debug(
                "TrendSignal directional score calculated: "
                "direction=%s, consistency=%s, score=%s.",
                direction,
                percentage,
                score,
            )

            return {
                "direction": direction,
                "score": score,
            }

        except Exception:
            logger.exception(
                "TrendSignal failed to calculate directional score."
            )
            raise

    # ------------------------------------------------------------------
    # CALCULATE PRICE STRUCTURE SCORE
    # ------------------------------------------------------------------
    def _calculate_price_structure_score(
        self,
        directional: dict,
        magnitude: dict,
    ) -> float | None:
        """
        Combine directional consistency and swing magnitude into one score.

        Args:
            directional: Dictionary containing the directional classification
                and directional score produced by _calculate_directional_score.
            magnitude: Dictionary containing the swing-magnitude classification
                and measurements returned by CalculationService.

        Returns:
            float | None: Combined price-structure score from 0 to 100,
                or None when directional or magnitude data is insufficient.

        Raises:
            ValueError: If the swing-magnitude classification is invalid.
            Exception: Re-raises unexpected errors after logging.
        """
        try:
            directional_score: float | None = directional.get("score")

            # Without an established direction, a combined score is invalid.
            if directional_score is None:
                logger.debug(
                    "Price structure score unavailable: "
                    "directional score is missing."
                )
                return None

            # Convert the shared magnitude classification into a
            # TrendSignal-specific scoring value.
            magnitude_score: float | None = self._score_swing_magnitude(
                magnitude
            )

            if magnitude_score is None:
                logger.debug(
                    "Price structure score unavailable: "
                    "magnitude score is missing."
                )
                return None

            # Amplify or reduce directional conviction according to
            # the measured magnitude of the confirmed swings.
            score: float = (
                50
                + (directional_score - 50)
                * (magnitude_score / 50)
            )

            # Protect the scoring contract from values outside 0-100.
            score = max(0.0, min(100.0, score))

            logger.debug(
                "Price structure score calculated: "
                "directional_score=%.2f, magnitude_score=%.2f, "
                "final_score=%.2f.",
                directional_score,
                magnitude_score,
                score,
            )

            return score

        except Exception:
            logger.exception(
                "TrendSignal failed to calculate price structure score."
            )
            raise



    # -------------------------------------------------------------------------
    # Evaluate Market Trend
    # -------------------------------------------------------------------------
    def evaluate(self, data: dict, context=None) -> dict:
        """
        Evaluate broad-market trend using moving averages and price structure.

        Args:
            data: Dictionary containing closing-price history under 'closes'
                and optional OHLC history under 'ohlc'.
            context: EvaluationContext providing the shared CalculationService,
                calculation cache, evaluation date, and configured cache TTLs.

        Returns:
            dict: Trend assessment containing:
                - status (str): Overall SMA-based trend classification.
                - proxy (str): Instrument used for trend analysis.
                - value (float): Latest closing price.
                - dma50 (float): 50-day simple moving average.
                - dma200 (float): 200-day simple moving average.
                - price_structure (dict): Structural classification, score,
                  confirmed swing highs, and confirmed swing lows.
                - evidence (dict): Raw inputs, calculated values, comparisons,
                  rule, and explanation.

        Raises:
            ValueError: If the evaluation context or required price data
                is missing or invalid.
            Exception: Re-raises unexpected calculation errors after logging.
        """
        try:
            # Retrieve the market data required for trend evaluation.
            closes = data.get("closes")
            ohlc = data.get("ohlc")

            if context is None:
                raise ValueError(
                    "TrendSignal requires an EvaluationContext "
                    "for shared calculations."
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

            # Reuse the evaluation-scoped calculation service and cache.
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

            price_vs_sma200_pct = (
                calculation_service.calculate_percentage_difference(
                    value=current,
                    reference_value=dma200_value,
                )
            )

            price_vs_sma200_score = self._score_price_vs_sma200(
                percentage_difference=price_vs_sma200_pct,
            )

        except Exception:
            logger.exception(
                "TrendSignal failed to calculate moving averages."
            )
            raise

        # Missing OHLC data disables Price Structure analysis only.
        ohlc_data = ohlc

        # ADX measures trend strength independently of trend direction.
        adx_result = {
            "value": None,
            "plus_di": None,
            "minus_di": None,
            "strength": "insufficient_data",
        }

        if (
            isinstance(ohlc_data, pd.DataFrame)
            and not ohlc_data.empty
        ):
            adx_period = self.adx_config.get("period", 14)
            adx_ttl = context.get_ttl_seconds("adx")

            valid_ohlc = ohlc_data.dropna(
                subset=["high", "low", "close"]
            )

            if len(valid_ohlc) >= 2 * adx_period:
                try:
                    values = calculation_service.calculate_adx(
                        ohlc=ohlc_data,
                        period=adx_period,
                        symbol=self.proxy,
                        as_of_date=as_of_date,
                        cache=cache,
                        ttl_seconds=adx_ttl,
                    )

                    adx_value = values["adx"]

                    if adx_value < 20:
                        strength = "weak"
                    elif adx_value < 25:
                        strength = "developing"
                    elif adx_value <= 40:
                        strength = "strong"
                    else:
                        strength = "very_strong"

                    adx_result = {
                        "value": adx_value,
                        "plus_di": values["plus_di"],
                        "minus_di": values["minus_di"],
                        "strength": strength,
                    }

                except (ValueError, TypeError, KeyError):
                    logger.exception(
                        "ADX calculation unavailable for %s; "
                        "continuing with the moving-average trend.",
                        self.proxy,
                    )

        logger.debug(
            "Trend SMA calculations completed: symbol=%s, "
            "current=%.4f, SMA50=%.4f, SMA200=%.4f.",
            self.proxy,
            current,
            dma50_value,
            dma200_value,
        )

        # Classify the broad-market trend using the latest price
        # relative to both moving averages.
        if min(dma50_value, dma200_value) <= current <= max(
            dma50_value,
            dma200_value,
        ):
            status = "neutral"
        elif current > max(dma50_value, dma200_value):
            status = "bullish"
        else:
            status = "bearish"

        # Initialize Price Structure results.
        price_structure_status: str = "insufficient_data"
        price_structure_score: float | None = None

        pivots: dict = {
            "swing_highs": [],
            "swing_lows": [],
        }

        # Initialize independent Break of Structure (BoS) and Change of Character (CHoCH) events.
        structure_breaks: dict = {
            "bos": None,
            "choch": None,
        }

        # Price Structure requires OHLC data to identify confirmed pivots.
        if ohlc_data is not None:
            try:
                # Identify confirmed swing highs and lows.
                # Signal-specific settings are passed without modifying
                # the shared CalculationService configuration.
                pivots = calculation_service.calculate_pivots(
                    ohlc=ohlc_data,
                    price_structure_config=self.price_structure_config,
                )

                # Verify that enough confirmed swing points exist.
                if calculation_service.has_sufficient_swing_points(
                    pivots=pivots,
                    price_structure_config=self.price_structure_config,
                ):
                    # Delegate structural classification to the shared service.
                    # Both swing highs and swing lows determine the result.
                    price_structure_status = (
                        calculation_service.classify_price_structure(
                            swing_high_points=pivots["swing_highs"],
                            swing_low_points=pivots["swing_lows"],
                            price_structure_config=self.price_structure_config,
                        )
                    )

                    # Calculate a score only for established bullish or bearish
                    # structures. Mixed and neutral structures remain unscored.
                    if price_structure_status in ("bullish", "bearish"):
                        high_directional = (
                            self._calculate_directional_score(
                                swing_points=pivots["swing_highs"],
                                calculation_service=calculation_service,
                            )
                        )

                        low_directional = (
                            self._calculate_directional_score(
                                swing_points=pivots["swing_lows"],
                                calculation_service=calculation_service,
                            )
                        )

                        # Calculate swing magnitude through the shared service.
                        high_magnitude = (
                            calculation_service.calculate_swing_magnitude(
                                swing_points=pivots["swing_highs"],
                                price_structure_config=self.price_structure_config,
                            )
                        )

                        low_magnitude = (
                            calculation_service.calculate_swing_magnitude(
                                swing_points=pivots["swing_lows"],
                                price_structure_config=self.price_structure_config,
                            )
                        )

                        # Combine directional consistency and magnitude.
                        high_score = self._calculate_price_structure_score(
                            high_directional,
                            high_magnitude,
                        )

                        low_score = self._calculate_price_structure_score(
                            low_directional,
                            low_magnitude,
                        )

                        # Give swing highs and lows equal weight.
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

                # Detect historical BoS and CHoCH whenever sufficient
                # swing points exist. The analyzer evaluates historical
                # direction independently of the current classification.
                # Event detection does not affect scoring.
                structure_breaks = (
                    calculation_service.detect_structure_breaks(
                        ohlc=ohlc_data,
                        pivots=pivots,
                        price_structure=price_structure_status,
                        price_structure_config=self.price_structure_config,
                    )
                )
            except Exception:
                logger.exception(
                    "TrendSignal failed during Price Structure analysis."
                )
                raise

        else:
            logger.info(
                "Price Structure analysis skipped: OHLC data is unavailable "
                "for %s.",
                self.proxy,
            )

        logger.debug(
            "Trend evaluation completed: symbol=%s, status=%s, "
            "price_structure=%s, price_structure_score=%s.",
            self.proxy,
            status,
            price_structure_status,
            price_structure_score,
        )

        # Return the established result structure and evidence.
        return {
            "status": status,
            "proxy": self.proxy,
            "value": current,
            "dma50": dma50_value,
            "dma200": dma200_value,
            "adx": adx_result,
            "price_structure": {
                "status": price_structure_status,
                "score": price_structure_score,
                "swing_highs": pivots["swing_highs"],
                "swing_lows": pivots["swing_lows"],
                "structure_breaks": structure_breaks,
            },
            "evidence": {
                "raw_inputs": {
                    "current": current,
                },
                "calculated_values": {
                    "dma50": dma50_value,
                    "dma200": dma200_value,
                    "price_vs_sma200_pct": price_vs_sma200_pct,
                    "adx": adx_result["value"],
                    "plus_di": adx_result["plus_di"],
                    "minus_di": adx_result["minus_di"],
                    "adx_strength": adx_result["strength"],
                },
                "scores": {
                    "price_vs_sma200": price_vs_sma200_score,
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

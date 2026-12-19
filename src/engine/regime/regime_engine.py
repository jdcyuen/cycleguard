
"""
================================================================================
CycleGuard — Market Regime Engine
================================================================================

PURPOSE
-------
Coordinates the construction, evaluation, and classification of market
regime signals.

ARCHITECTURAL POSITION
---------------------
The RegimeEngine belongs to the market regime domain layer.

It coordinates three separate responsibilities through dedicated components:

    SignalFactory
        Dynamically creates configured MarketSignal implementations.

    SignalAggregator
        Evaluates the configured signal instances against market data.

    RegimeClassifier
        Determines the resulting market regime from signal results.

The engine coordinates these components without implementing their
individual business rules.

RESPONSIBILITIES
----------------
1. Validate the supplied regime configuration.
2. Read signal definitions from regime.yaml.
3. Instantiate enabled signals through SignalFactory.
4. Skip signals explicitly marked as disabled.
5. Validate regime conditions against enabled signals.
6. Coordinate signal evaluation through SignalAggregator.
7. Classify evaluated results through RegimeClassifier.
8. Log initialization, evaluation, and failure information.

CONFIGURATION
-------------
Signal definitions and regime conditions are controlled by regime.yaml.

Each signal definition supports:

    class_path:
        Fully qualified Python implementation path.

    enabled:
        Whether the signal participates in regime evaluation.
        Defaults to True when omitted.

    Additional properties:
        Signal-specific configuration passed to the constructor.

ERROR HANDLING
--------------
Configuration errors are rejected during initialization.

Signal construction, evaluation, and classification failures are logged
with context and propagated to the calling application.

The engine does not silently substitute implementations, ignore failures,
or return potentially misleading regime classifications.

DATA SAFETY
-----------
The engine evaluates supplied market data only.

It does not:
- Modify portfolio positions.
- Create or execute trades.
- Change account allocations.
- Persist market evaluations.

================================================================================
"""

import logging
from typing import Any

from .regime_classifier import RegimeClassifier
from .signal_aggregator import SignalAggregator
from .signal_factory import SignalFactory
from .evaluation_context import EvaluationContext


logger = logging.getLogger(__name__)


class RegimeEngine:
    """
    Coordinates market signal evaluation and regime classification.

    The engine delegates signal construction, signal evaluation, and regime
    classification to their respective components.

    Attributes:
        config: Validated regime configuration.
        aggregator: Coordinates evaluation of enabled market signals.
        classifier: Classifies the market using evaluated signal results.
    """

    def __init__(
        self,
        config: dict[str, Any],
    ) -> None:
        """
        Initialize the market regime engine.

        Initialization follows this sequence:

        1. Validate the overall configuration.
        2. Validate and instantiate enabled signals.
        3. Reject configurations without enabled signals.
        4. Validate regime conditions against enabled signals.
        5. Initialize the signal aggregator and regime classifier.

        Args:
            config: Parsed regime_system configuration.

        Raises:
            TypeError: If configuration structures or property types are invalid.
            ValueError: If no signals are enabled or regime conditions
                reference unavailable signals.
            Exception: If signal construction or component initialization fails.
        """

        logger.info("Initializing Market Regime Engine.")

        # Validate the root configuration before accessing its properties.
        if not isinstance(config, dict):
            logger.error(
                "Invalid regime configuration: expected dictionary, received %s.",
                type(config).__name__,
            )
            raise TypeError(
                "Regime configuration must be a dictionary."
            )

        self.config = config

        # Extract the signal definitions from the parsed YAML configuration.
        signal_configs: Any = config.get("signals", {})

        if not isinstance(signal_configs, dict):
            logger.error(
                "Invalid signal configuration: expected dictionary, received %s.",
                type(signal_configs).__name__,
            )
            raise TypeError(
                "Signal configuration must be a dictionary."
            )

        logger.debug(
            "Found %d configured market signal definitions.",
            len(signal_configs),
        )

        enabled_signal_names: set[str] = set()
        signals = []

        # Construct only signals that are enabled in regime.yaml.
        for name, signal_config in signal_configs.items():

            logger.debug(
                "Processing market signal configuration '%s'.",
                name,
            )

            if not isinstance(signal_config, dict):
                logger.error(
                    "Invalid configuration for signal '%s': "
                    "expected dictionary, received %s.",
                    name,
                    type(signal_config).__name__,
                )
                raise TypeError(
                    f"Configuration for signal '{name}' must be a dictionary."
                )

            # Missing enabled properties default to True for compatibility.
            enabled: Any = signal_config.get("enabled", True)

            if not isinstance(enabled, bool):
                logger.error(
                    "Invalid enabled property for signal '%s': expected bool, "
                    "received %s.",
                    name,
                    type(enabled).__name__,
                )
                raise TypeError(
                    f"Enabled property for signal '{name}' must be a boolean."
                )

            if not enabled:
                logger.info(
                    "Market signal '%s' is disabled; skipping initialization.",
                    name,
                )
                continue

            # Delegate implementation loading and object creation to the factory.
            try:
                signal = SignalFactory.create(
                    name,
                    signal_config,
                )

            except Exception:
                logger.exception(
                    "Failed to initialize enabled market signal '%s'.",
                    name,
                )
                raise

            signals.append(signal)
            enabled_signal_names.add(name)

            logger.debug(
                "Market signal '%s' initialized successfully.",
                name,
            )

        # An engine without signals cannot produce a meaningful evaluation.
        if not signals:
            logger.error(
                "Market Regime Engine initialization failed: "
                "no enabled market signals were configured."
            )
            raise ValueError(
                "RegimeEngine requires at least one enabled market signal."
            )

        logger.info(
            "Successfully initialized %d enabled market signals.",
            len(signals),
        )

        # Ensure every regime condition can be evaluated.
        self._validate_regime_conditions(
            config.get("regimes", {}),
            enabled_signal_names,
        )

        # Initialize the orchestration components.
        try:
            self.aggregator = SignalAggregator(signals)
            self.classifier = RegimeClassifier(config)

        except Exception:
            logger.exception(
                "Failed to initialize Market Regime Engine components."
            )
            raise

        logger.info(
            "Market Regime Engine initialized successfully. "
            "Enabled signals: %s.",
            ", ".join(sorted(enabled_signal_names)),
        )

    @staticmethod
    def _validate_regime_conditions(
        regimes: dict[str, Any],
        enabled_signal_names: set[str],
    ) -> None:
        """
        Validate regime definitions and their signal dependencies.

        Every signal referenced by a regime condition must be configured
        and enabled.

        This prevents a disabled or undefined signal from silently causing
        a regime condition to fail and potentially producing a misleading
        fallback classification.

        Args:
            regimes: Configured regime definitions.
            enabled_signal_names: Names of successfully initialized signals.

        Raises:
            TypeError: If regime definitions or conditions are invalid.
            ValueError: If a regime references an unavailable signal.
        """

        if not isinstance(regimes, dict):
            logger.error(
                "Invalid regime definitions: expected dictionary, received %s.",
                type(regimes).__name__,
            )
            raise TypeError(
                "Regime definitions must be a dictionary."
            )

        logger.debug(
            "Validating %d configured regime definitions.",
            len(regimes),
        )

        for regime_name, regime_definition in regimes.items():

            if not isinstance(regime_definition, dict):
                logger.error(
                    "Invalid definition for regime '%s'.",
                    regime_name,
                )
                raise TypeError(
                    f"Definition for regime '{regime_name}' must be a dictionary."
                )

            conditions: Any = regime_definition.get("conditions", {})

            if not isinstance(conditions, dict):
                logger.error(
                    "Invalid conditions for regime '%s'.",
                    regime_name,
                )
                raise TypeError(
                    f"Conditions for regime '{regime_name}' must be a dictionary."
                )

            logger.debug(
                "Validating %d signal conditions for regime '%s'.",
                len(conditions),
                regime_name,
            )

            for signal_name in conditions:

                if signal_name not in enabled_signal_names:
                    logger.error(
                        "Regime '%s' references unavailable signal '%s'. "
                        "Enabled signals: %s.",
                        regime_name,
                        signal_name,
                        ", ".join(sorted(enabled_signal_names)),
                    )
                    raise ValueError(
                        f"Regime '{regime_name}' references signal "
                        f"'{signal_name}', which is not configured and enabled."
                    )

        logger.info(
            "All regime definitions reference configured and enabled signals."
        )

    def evaluate(
        self,
        data: dict[str, Any],
        context: EvaluationContext | None = None,
    ) -> dict[str, Any]:
        """
        Evaluate enabled signals and classify the resulting market regime.

        Signal evaluation and classification are delegated to their
        respective components.

        Args:
            data: Market data supplied to the configured signals.

        Returns:
            Dictionary containing:
                signals: Individual signal evaluation results.
                regime: Classified market regime.

        Raises:
            TypeError: If supplied market data is not a dictionary.
            Exception: If signal evaluation or regime classification fails.
        """

        if not isinstance(data, dict):
            logger.error(
                "Market regime evaluation received invalid data: "
                "expected dictionary, received %s.",
                type(data).__name__,
            )
            raise TypeError(
                "Market regime evaluation data must be a dictionary."
            )

        logger.info(
            "Starting market regime evaluation using %d configured signals.",
            len(self.aggregator.signals),
        )

        try:
            # Evaluate each configured signal against the supplied market data.
            signal_results = self.aggregator.evaluate(
                data,
                context=context,
            )

            logger.debug(
                "Market signal evaluation completed. Evaluated signals: %s.",
                ", ".join(signal_results.keys()),
            )

            # Classify the market using the aggregated signal results.
            regime = self.classifier.classify(signal_results)

        except Exception:
            logger.exception(
                "Market regime evaluation failed."
            )
            raise

        logger.info(
            "Market regime evaluation completed successfully. "
            "Classified regime: %s.",
            regime,
        )

        return {
            "signals": signal_results,
            "regime": regime,
        }

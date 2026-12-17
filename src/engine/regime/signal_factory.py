
"""
================================================================================
CycleGuard — Market Regime Signal Factory
================================================================================

PURPOSE
-------
Creates market regime signal instances using class paths defined in the
central regime.yaml configuration.

ARCHITECTURAL POSITION
----------------------
The SignalFactory belongs to the market regime domain layer.

It separates signal implementation selection from signal evaluation.
The factory does not evaluate market data, aggregate signal results, or
classify market regimes.

RESPONSIBILITIES
----------------
1. Read the configured class_path for a requested signal.
2. Dynamically import the configured Python implementation.
3. Verify that the implementation inherits from MarketSignal.
4. Instantiate the signal using its configuration.
5. Log signal creation and configuration errors.

CONFIGURATION
-------------
Signal implementations are declared in:

    src/config/system/regime.yaml

Example:

    signals:
      trend:
        class_path: "engine.regime.signals.trend.TrendSignal"
        enabled: true
        inputs:
          - "SPY"
        method: "price_vs_sma"

The YAML configuration controls which implementation is selected and
provides the parameters passed to its constructor.

ADDING A NEW SIGNAL
-------------------
To introduce a new signal:

1. Implement a class inheriting from MarketSignal.
2. Implement its name property and evaluate() method.
3. Add its class_path and configuration to regime.yaml.

No changes to SignalFactory are required.

DEPENDENCIES
------------
- MarketSignal: Abstract contract for all market regime signals.
- importlib: Dynamically loads configured signal implementations.
- logging: Records signal creation and configuration errors.

ERROR HANDLING
--------------
- Missing class_path: ValueError.
- Invalid class_path: ValueError.
- Import or class lookup failure: ValueError.
- Invalid implementation type: TypeError.
- Signal constructor failure: Original exception is propagated.

The factory does not silently substitute another signal implementation.

DATA SAFETY
-----------
The factory does not access databases, retrieve market data, modify account
positions, or execute trades.

It only creates configured signal objects.

================================================================================
"""

import logging
from importlib import import_module
from typing import Any

from .signals.base import MarketSignal


logger = logging.getLogger(__name__)


class SignalFactory:
    """
    Creates MarketSignal instances from YAML configuration.

    The factory dynamically resolves the implementation class specified
    by each signal's class_path property.
    """

    @classmethod
    def create(
        cls,
        name: str,
        config: dict[str, Any],
    ) -> MarketSignal:
        """
        Create a configured market signal.

        Args:
            name: Unique signal name from regime.yaml.
            config: Configuration dictionary for the requested signal.

        Returns:
            An instantiated MarketSignal implementation.

        Raises:
            ValueError: If the class path is missing or cannot be loaded.
            TypeError: If the configured class does not implement MarketSignal.
            Exception: If the signal constructor fails.
        """

        logger.debug(
            "Creating market signal '%s'.",
            name,
        )

        if not isinstance(config, dict):
            logger.error(
                "Invalid configuration for signal '%s': expected a dictionary.",
                name,
            )
            raise TypeError(
                f"Configuration for signal '{name}' must be a dictionary."
            )

        signal_class = cls._load_signal_class(name, config)

        try:
            signal = signal_class(config)

        except Exception:
            logger.exception(
                "Failed to instantiate market signal '%s' using '%s'.",
                name,
                config.get("class_path"),
            )
            raise

        logger.info(
            "Successfully created market signal '%s' using '%s'.",
            name,
            config["class_path"],
        )

        return signal

    @staticmethod
    def _load_signal_class(
        name: str,
        config: dict[str, Any],
    ) -> type[MarketSignal]:
        """
        Load and validate the configured MarketSignal implementation.
        """

        class_path: Any = config.get("class_path")

        if not isinstance(class_path, str) or not class_path.strip():
            logger.error(
                "Signal '%s' is missing a valid class_path.",
                name,
            )
            raise ValueError(
                f"Signal '{name}' is missing its class_path configuration."
            )

        module_path, separator, class_name = class_path.rpartition(".")

        if not separator or not module_path or not class_name:
            logger.error(
                "Invalid class_path '%s' configured for signal '%s'.",
                class_path,
                name,
            )
            raise ValueError(
                f"Invalid class_path for signal '{name}': {class_path}"
            )

        logger.debug(
            "Loading implementation for signal '%s' from '%s'.",
            name,
            class_path,
        )

        try:
            module = import_module(module_path)
            signal_class: Any = getattr(module, class_name)

        except (ImportError, AttributeError) as exc:
            logger.exception(
                "Unable to load implementation for signal '%s' from '%s'.",
                name,
                class_path,
            )
            raise ValueError(
                f"Unable to load signal '{name}' from '{class_path}'."
            ) from exc

        if not isinstance(signal_class, type) or not issubclass(
            signal_class,
            MarketSignal,
        ):
            logger.error(
                "Configured implementation '%s' for signal '%s' "
                "does not inherit from MarketSignal.",
                class_path,
                name,
            )
            raise TypeError(
                f"Configured class '{class_path}' must inherit from MarketSignal."
            )

        logger.debug(
            "Validated MarketSignal implementation for '%s'.",
            name,
        )

        return signal_class

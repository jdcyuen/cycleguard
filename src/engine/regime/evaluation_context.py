"""
Module: evaluation_context.py

Purpose:
    Provides a shared, evaluation-scoped environment for calculations
    performed by market signals and application services.

Architectural responsibilities:
    1. Assign a unique identity to each market evaluation.
    2. Establish the evaluation date, including historical evaluations.
    3. Own the calculation cache for the evaluation's lifetime.
    4. Provide one shared CalculationService instance.
    5. Supply cache expiration settings to calculation consumers.

Cache lifecycle:
    Each complete market evaluation receives a new EvaluationContext.
    Its cache is shared by all participating signals and services.
    A subsequent evaluation receives a separate cache.

    This prevents calculations from one market-data snapshot from
    accidentally being reused for another snapshot.

Separation of responsibilities:
    EvaluationContext manages evaluation resources and cache settings.
    CalculationService performs mathematical calculations.
    Market data providers retrieve market data.
    Market signals interpret calculated results.

Error handling:
    Invalid configuration and unexpected initialization errors are
    logged and propagated. The application must not silently continue
    with an incorrectly configured evaluation context.
"""

from __future__ import annotations

import logging

from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import uuid4

from services.calculation_service import CalculationService


# Use the application's configured logging hierarchy.
logger = logging.getLogger(__name__)


@dataclass
class EvaluationContext:
    """
    Holds resources shared throughout one complete market evaluation.

    An instance should be created once when an evaluation begins and
    passed to every participating signal and service.

    Attributes:
        as_of_date:
            Date associated with the market evaluation. Historical
            evaluations use their requested historical date rather
            than the current system date.

        calculation_cache_config:
            Cache settings loaded from the system configuration YAML.

        evaluation_id:
            Unique identifier used to distinguish evaluations in logs
            and to support future diagnostic and audit functionality.

        calculation_service:
            One CalculationService instance shared during this
            evaluation. It performs calculations but does not retrieve
            market data or interpret market conditions.

        cache:
            Dictionary containing calculated values and expiration
            timestamps. It is owned by this context and is not shared
            with other evaluations.
    """

    # The date identifies the market snapshot being evaluated.
    # It is especially important when running historical evaluations.
    as_of_date: date

    # Configuration is supplied by the application rather than
    # loaded directly here. This keeps the context independent
    # of the configuration-loading mechanism.
    calculation_cache_config: dict[str, Any]

    # Generate a distinct ID for every evaluation.
    # This makes it easier to associate log messages and diagnostics
    # with the evaluation that produced them.
    evaluation_id: str = field(
        default_factory=lambda: str(uuid4())
    )

    # Create one calculation service per context.
    # All calculations within this evaluation use the same instance.
    calculation_service: CalculationService = field(
        default_factory=CalculationService
    )

    # Cache structure:
    # {
    #     "calculation_key": (calculated_value, expiration_timestamp)
    # }
    #
    # The dictionary is created separately for each context.
    # No global cache or cross-evaluation sharing is permitted.
    cache: dict[str, tuple[float, float]] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """
        Validate required context data after dataclass initialization.

        Dataclasses automatically generate the constructor. This method
        provides the validation and initialization logging that would
        otherwise need to be repeated by callers.
        """
        try:
            # A valid evaluation date is required for reproducible
            # current and historical market calculations.
            if not isinstance(self.as_of_date, date):
                raise TypeError(
                    "as_of_date must be a datetime.date."
                )

            # Cache configuration must be a mapping loaded from YAML.
            if not isinstance(self.calculation_cache_config, dict):
                raise TypeError(
                    "calculation_cache_config must be a dictionary."
                )

            logger.info(
                "Created evaluation context %s for date %s.",
                self.evaluation_id,
                self.as_of_date,
            )

        except Exception:
            # Log the original exception and preserve the traceback.
            # Do not create a partially initialized context.
            logger.exception(
                "Failed to initialize evaluation context."
            )
            raise

    def get_ttl_seconds(self, calculation_name: str) -> int:
        """
        Retrieve the cache lifetime for a specified calculation.

        Configuration hierarchy:
            1. Check whether caching is globally enabled.
            2. Look for a calculation-specific TTL.
            3. If none exists, use the default TTL.

        Example:
            SMA configured for 1800 seconds.
            ADX configured for 1800 seconds.
            Historical returns configured for 3600 seconds.

        A TTL of zero means that cached results are not reused.
        Calculations still use the same evaluation's market-data
        snapshot; expiration must never trigger a data-provider fetch.

        Args:
            calculation_name:
                Name identifying the calculation, such as 'sma'.

        Returns:
            int: Cache lifetime in seconds.
        """
        try:
            # Reject missing or invalid calculation identifiers.
            if (
                not isinstance(calculation_name, str)
                or not calculation_name.strip()
            ):
                raise ValueError(
                    "calculation_name must be a non-empty string."
                )

            # Global switch allows cache reuse to be disabled without
            # removing individual calculation configurations.
            if not self.calculation_cache_config.get("enabled", True):
                logger.debug(
                    "Calculation cache disabled for evaluation %s.",
                    self.evaluation_id,
                )
                return 0

            # Default lifetime applies when a calculation does not
            # define its own TTL in the YAML configuration.
            default_ttl = self.calculation_cache_config.get(
                "default_ttl_seconds", 1800
            )

            # Retrieve the calculation-specific settings.
            calculations = self.calculation_cache_config.get(
                "calculations", {}
            )

            if not isinstance(calculations, dict):
                raise ValueError(
                    "'calculations' cache configuration "
                    "must be a dictionary."
                )

            calculation_config = calculations.get(
                calculation_name, {}
            )

            if not isinstance(calculation_config, dict):
                raise ValueError(
                    f"Invalid cache configuration for "
                    f"'{calculation_name}'."
                )

            # A calculation-specific TTL takes precedence over
            # the default TTL.
            ttl_seconds = calculation_config.get(
                "ttl_seconds", default_ttl
            )

            # bool is a subclass of int in Python, so explicitly
            # reject True and False as invalid TTL values.
            if (
                isinstance(ttl_seconds, bool)
                or not isinstance(ttl_seconds, int)
                or ttl_seconds < 0
            ):
                raise ValueError(
                    f"Invalid TTL for '{calculation_name}': "
                    f"{ttl_seconds!r}. Expected a non-negative integer."
                )

            logger.debug(
                "Cache TTL for calculation '%s' in evaluation %s: "
                "%d seconds.",
                calculation_name,
                self.evaluation_id,
                ttl_seconds,
            )

            return ttl_seconds

        except Exception:
            # Preserve the original error so the calling service
            # can handle the failure appropriately.
            logger.exception(
                "Unable to retrieve cache TTL for calculation '%s' "
                "in evaluation %s.",
                calculation_name,
                self.evaluation_id,
            )
            raise

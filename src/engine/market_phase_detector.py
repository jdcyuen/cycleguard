"""
Market Phase Detector.

Retrieves and prepares market data for market-regime evaluation.

Responsibilities:
- Collect configured ticker inputs from regime signals.
- Retrieve daily closing-price and OHLC market data.
- Retrieve the latest CAPE observation.
- Prepare a normalized data structure for RegimeEngine.

Technical indicators and market interpretation belong to individual signals.
"""

import logging

import pandas as pd

from config.config_manager import get_config
from data.providers.cape_data_provider import CapeDataProvider
from data.providers.idata_provider import IDataProvider
from data.providers.yfinance_data_provider import YFinanceDataProvider


logger = logging.getLogger(__name__)

class MarketPhaseDetector:
    """
    Fetches and prepares market data for the RegimeEngine.
    """

    def __init__(
        self,
        config=None,
        data_provider: IDataProvider = None,
        cape_data_provider: CapeDataProvider = None,
    ):
        self.config = config if config else get_config()
        self.regime_config = self.config.get("regime", {}).get("regime_system", {})
        self.signals = self.regime_config.get("signals", {})
        self.data_provider = data_provider if data_provider else YFinanceDataProvider()
        self.cape_data_provider = (
            cape_data_provider if cape_data_provider else CapeDataProvider()
        )
        logger.debug(
            "MarketPhaseDetector initialized with data_provider=%s, "
            "cape_data_provider=%s",
            type(self.data_provider).__name__,
            type(self.cape_data_provider).__name__,
        )

    def _fetch_daily_closes(
        self,
        tickers: list[str],
        period: str = "1y",
    ) -> pd.DataFrame:
        """
        Fetch daily closing prices through the configured data provider.

        Required market data failures are logged and re-raised so the
        caller can handle the failed regime evaluation.
        """
        if not tickers:
            logger.warning("No tickers supplied for daily close retrieval.")
            return pd.DataFrame()

        logger.debug(
            "Requesting daily closes: tickers=%s, period=%s",
            tickers,
            period,
        )

        try:
            closes = self.data_provider.fetch_multiple_tickers(
                tickers,
                period=period,
            )

            if not isinstance(closes, pd.DataFrame):
                raise TypeError(
                    "Market data provider must return a pandas DataFrame; "
                    f"received {type(closes).__name__}."
                )

        except Exception:
            logger.exception(
                "Failed to fetch daily closing prices for tickers=%s.",
                tickers,
            )
            raise

        logger.debug(
            "Retrieved daily closes: rows=%d, columns=%d",
            len(closes),
            len(closes.columns),
        )

        return closes
		
    def _fetch_trend_ohlc(self) -> pd.DataFrame:
        """
        Fetch OHLC history for the configured Trend instrument.

        OHLC is optional. If the provider does not support it or
        retrieval fails, return an empty DataFrame so TrendSignal
        can continue without price-structure evidence.
        """
        trend_config = self.signals.get("trend", {})
        trend_inputs = trend_config.get("inputs", ["^GSPC"])

        if not trend_inputs:
            logger.warning(
                "No Trend instrument configured; OHLC data unavailable."
            )
            return pd.DataFrame()

        trend_proxy = trend_inputs[0]
        history_period = trend_config.get("history_period", "2y")

        fetch_ohlc = getattr(self.data_provider, "fetch_ohlc", None)

        if not callable(fetch_ohlc):
            logger.warning(
                "Provider %s does not support OHLC retrieval.",
                type(self.data_provider).__name__,
            )
            return pd.DataFrame()

        try:
            ohlc = fetch_ohlc(
                trend_proxy,
                period=history_period,
            )

            if not isinstance(ohlc, pd.DataFrame):
                raise TypeError(
                    "OHLC provider must return a pandas DataFrame; "
                    f"received {type(ohlc).__name__}."
                )

        except Exception:
            logger.exception(
                "OHLC retrieval failed for %s; "
                "Trend price-structure analysis will be unavailable.",
                trend_proxy,
            )
            return pd.DataFrame()

        logger.debug(
            "Retrieved Trend OHLC: symbol=%s, rows=%d, period=%s",
            trend_proxy,
            len(ohlc),
            history_period,
        )

        return ohlc


    def get_regime_data(self) -> dict:
        """
        Fetch and prepare market data for the RegimeEngine.

        Returns the normalized data structure expected by regime signals.
        """
        # Read configured inputs and apply defaults for required signals.
        try:
            trend_inputs = self.signals.get("trend", {}).get("inputs")
            if not trend_inputs:
                # Use the S&P 500 index when no Trend ticker is configured.
                logger.warning(
                    "No Trend ticker configured; defaulting to ^GSPC."
                )
                trend_inputs = ["^GSPC"]

            volatility_inputs = self.signals.get(
                "volatility", {}
            ).get("inputs")
            if not volatility_inputs:
                # Use VIX when no Volatility ticker is configured.
                logger.warning(
                    "No Volatility ticker configured; defaulting to ^VIX."
                )
                volatility_inputs = ["^VIX"]
            # Required signal inputs must be non-empty lists of ticker strings.
            for signal_name, inputs in (
                ("trend", trend_inputs),
                ("volatility", volatility_inputs),
            ):
                if (
                    not isinstance(inputs, list)
                    or not inputs
                    or not all(
                        isinstance(ticker, str) and ticker.strip()
                        for ticker in inputs
                    )
                ):
                    raise ValueError(
                        f"Invalid required ticker configuration for "
                        f"signal '{signal_name}': {inputs!r}"
                    )

            trend_proxy = trend_inputs[0]
            vix = volatility_inputs[0]

            # Optional signals may have no configured inputs.
            optional_inputs = {}
            for signal_name, defaults in (
                ("leadership", ["SMH", "QQQ"]),
                ("credit", ["JNK", "SHY"]),
                ("breadth", []),
            ):
                inputs = self.signals.get(signal_name, {}).get(
                    "inputs", defaults
                ) or []

                if not isinstance(inputs, list) or not all(
                    isinstance(ticker, str) and ticker.strip()
                    for ticker in inputs
                ):
                    raise ValueError(
                        f"Invalid ticker configuration for signal "
                        f"'{signal_name}': {inputs!r}"
                    )

                optional_inputs[signal_name] = inputs

            leadership_inputs = optional_inputs["leadership"]
            credit_inputs = optional_inputs["credit"]
            breadth_inputs = optional_inputs["breadth"]

        except (AttributeError, TypeError, ValueError):
            logger.exception(
                "Invalid market-regime signal ticker configuration."
            )
            raise

        # Collect unique configured inputs in a predictable order.
        all_tickers = sorted(
            {
                trend_proxy,
                vix,
                *leadership_inputs,
                *credit_inputs,
                *breadth_inputs,
            }
        )

        logger.debug(
            "Fetching regime market data for %d tickers: %s",
            len(all_tickers),
            sorted(all_tickers),
        )

        closes = self._fetch_daily_closes(all_tickers, period="1y")
        ohlc = self._fetch_trend_ohlc()

        logger.debug(
            "Fetched regime market data: rows=%d, columns=%d",
            len(closes),
            len(closes.columns) if not closes.empty else 0,
        )

        if closes.empty:
            logger.warning("No market data returned for regime evaluation.")

            return {
                "latest": {},
                "closes": closes,
                "ohlc": ohlc,
            }

        latest = closes.ffill().iloc[-1]
        cape = self.cape_data_provider.get_latest()
		
        logger.debug(
            "Retrieved latest CAPE observation: date=%s, value=%.4f",
            cape["date"],
            cape["cape"],
        )

        return {
            "latest": {
                **latest.to_dict(),
                "CAPE": cape["cape"],
            },
            "closes": closes,
            "ohlc": ohlc,
        }


    
import pandas as pd
import pytest

from data.providers.data_provider_error import DataProviderError
from data.providers.yfinance_data_provider import YFinanceDataProvider


def test_fetch_data_raises_data_provider_error_on_yfinance_failure(monkeypatch):
    def mock_download(*args, **kwargs):
        raise RuntimeError("Yahoo Finance unavailable")

    monkeypatch.setattr(
        "data.providers.yfinance_data_provider.yf.download",
        mock_download,
    )

    provider = YFinanceDataProvider()

    with pytest.raises(DataProviderError):
        provider.fetch_data("SPY", "2025-01-01")

def test_fetch_multiple_tickers_raises_data_provider_error_on_yfinance_failure(
    monkeypatch,
):
    def mock_download(*args, **kwargs):
        raise RuntimeError("Yahoo Finance unavailable")

    monkeypatch.setattr(
        "data.providers.yfinance_data_provider.yf.download",
        mock_download,
    )

    provider = YFinanceDataProvider()

    with pytest.raises(DataProviderError):
        provider.fetch_multiple_tickers(["SPY", "QQQ"])
		

def test_fetch_ohlc_returns_normalized_columns(monkeypatch):
    mock_df = pd.DataFrame(
        {
            "High": [105.0, 106.0],
            "Low": [99.0, 100.0],
            "Close": [103.0, 104.0],
        },
        index=pd.date_range("2026-01-01", periods=2),
    )

    def mock_download(*args, **kwargs):
        assert args[0] == "^GSPC"
        assert kwargs["period"] == "2y"
        assert kwargs["auto_adjust"] is False
        return mock_df

    monkeypatch.setattr(
        "data.providers.yfinance_data_provider.yf.download",
        mock_download,
    )

    provider = YFinanceDataProvider()
    result = provider.fetch_ohlc("^GSPC")

    assert list(result.columns) == ["high", "low", "close"]
    assert result.iloc[0].tolist() == [105.0, 99.0, 103.0]


def test_fetch_ohlc_raises_data_provider_error_on_yfinance_failure(monkeypatch):
    def mock_download(*args, **kwargs):
        raise RuntimeError("Yahoo Finance unavailable")

    monkeypatch.setattr(
        "data.providers.yfinance_data_provider.yf.download",
        mock_download,
    )

    provider = YFinanceDataProvider()

    with pytest.raises(DataProviderError):
        provider.fetch_ohlc("^GSPC")


def test_fetch_ohlc_raises_data_provider_error_on_empty_response(monkeypatch):
    def mock_download(*args, **kwargs):
        return pd.DataFrame()

    monkeypatch.setattr(
        "data.providers.yfinance_data_provider.yf.download",
        mock_download,
    )

    provider = YFinanceDataProvider()

    with pytest.raises(DataProviderError):
        provider.fetch_ohlc("^GSPC")

from datetime import date

import pandas as pd
import pytest

from services.calculation_service import CalculationService


@pytest.fixture
def service() -> CalculationService:
    return CalculationService()


@pytest.fixture
def prices() -> pd.Series:
    return pd.Series(
        range(1, 251),
        dtype=float,
        index=pd.date_range("2026-01-01", periods=250, freq="B"),
    )


@pytest.fixture
def cache() -> dict:
    return {}


def test_calculates_sma_50(
    service: CalculationService,
    prices: pd.Series,
    cache: dict,
) -> None:
    result = service.calculate_sma(
        prices, 50, "^GSPC", date(2026, 12, 18),
        "adjusted_close", cache, 1800,
    )

    assert result == pytest.approx(225.5)


def test_calculates_sma_200(
    service: CalculationService,
    prices: pd.Series,
    cache: dict,
) -> None:
    result = service.calculate_sma(
        prices, 200, "^GSPC", date(2026, 12, 18),
        "adjusted_close", cache, 1800,
    )

    assert result == pytest.approx(150.5)


def test_reuses_cached_result(
    service: CalculationService,
    prices: pd.Series,
    cache: dict,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = service.calculate_sma(
        prices, 50, "^GSPC", date(2026, 12, 18),
        "adjusted_close", cache, 1800,
    )

    def unexpected_calculation(*args, **kwargs):
        raise AssertionError("SMA should have been retrieved from cache.")

    monkeypatch.setattr(
        pd.Series,
        "rolling",
        unexpected_calculation,
    )

    second = service.calculate_sma(
        prices, 50, "^GSPC", date(2026, 12, 18),
        "adjusted_close", cache, 1800,
    )

    assert second == first


def test_expired_cache_entry_is_recalculated(
    service: CalculationService,
    prices: pd.Series,
    cache: dict,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = {"now": 100.0}
    monkeypatch.setattr(
        "services.calculation_service.time.monotonic",
        lambda: clock["now"],
    )

    first = service.calculate_sma(
        prices, 50, "^GSPC", date(2026, 12, 18),
        "adjusted_close", cache, 10,
    )

    clock["now"] = 111.0

    changed_prices = prices + 100

    second = service.calculate_sma(
        changed_prices, 50, "^GSPC", date(2026, 12, 18),
        "adjusted_close", cache, 10,
    )

    assert second != first
    assert second == pytest.approx(first + 100)


def test_cache_key_separates_calculation_metadata(
    service: CalculationService,
    prices: pd.Series,
    cache: dict,
) -> None:
    metadata = [
        ("^GSPC", date(2026, 12, 18), "close"),
        ("SPY", date(2026, 12, 18), "close"),
        ("^GSPC", date(2026, 12, 17), "close"),
        ("^GSPC", date(2026, 12, 18), "adjusted_close"),
    ]

    for symbol, evaluation_date, price_basis in metadata:
        service.calculate_sma(
            prices, 50, symbol, evaluation_date,
            price_basis, cache, 1800,
        )

    assert len(cache) == len(metadata)


def test_zero_ttl_calculates_without_caching(
    service: CalculationService,
    prices: pd.Series,
    cache: dict,
) -> None:
    result = service.calculate_sma(
        prices, 50, "^GSPC", date(2026, 12, 18),
        "close", cache, 0,
    )

    assert result == pytest.approx(225.5)
    assert cache == {}


def test_empty_price_series_is_rejected(
    service: CalculationService,
    cache: dict,
) -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        service.calculate_sma(
            pd.Series(dtype=float), 50, "^GSPC",
            date(2026, 12, 18), "close", cache, 1800,
        )


def test_insufficient_history_returns_nan(
    service: CalculationService,
    cache: dict,
) -> None:
    short_prices = pd.Series([100.0, 101.0, 102.0])

    result = service.calculate_sma(
        short_prices, 50, "^GSPC", date(2026, 12, 18),
        "adjusted_close", cache, 1800,
    )

    assert pd.isna(result)


@pytest.mark.parametrize(
    "period, ttl, symbol, price_basis",
    [
        (0, 1800, "^GSPC", "adjusted_close"),
        (-1, 1800, "^GSPC", "adjusted_close"),
        (50, -1, "^GSPC", "adjusted_close"),
        (50, 1800, "", "adjusted_close"),
        (50, 1800, "^GSPC", ""),
    ],
)
def test_rejects_invalid_inputs(
    service: CalculationService,
    prices: pd.Series,
    cache: dict,
    period: int,
    ttl: int,
    symbol: str,
    price_basis: str,
) -> None:
    with pytest.raises(ValueError):
        service.calculate_sma(
            prices, period, symbol, date(2026, 12, 18),
            price_basis, cache, ttl,
        )

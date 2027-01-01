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

@pytest.mark.parametrize(
    "direction, expected_di",
    [
        ("bullish", "plus_di"),
        ("bearish", "minus_di"),
    ],
)
def test_calculates_adx_for_strong_trends(
    service: CalculationService,
    cache: dict,
    direction: str,
    expected_di: str,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=40)

    if direction == "bullish":
        close = pd.Series(
            [100.0 + i for i in range(40)],
            index=dates,
        )
    else:
        close = pd.Series(
            [200.0 - i for i in range(40)],
            index=dates,
        )

    ohlc = pd.DataFrame(
        {
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
        }
    )

    result = service.calculate_adx(
        ohlc=ohlc,
        period=14,
        symbol="^GSPC",
        as_of_date=date(2026, 12, 18),
        cache=cache,
        ttl_seconds=1800,
    )

    assert set(result) == {"adx", "plus_di", "minus_di"}
    assert result["adx"] > 25.0
    assert result[expected_di] > 0.0

    opposite_di = "minus_di" if expected_di == "plus_di" else "plus_di"
    assert result[opposite_di] == pytest.approx(0.0)

def test_adx_reuses_cached_result(
    service: CalculationService,
    cache: dict,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=40)
    close = pd.Series(
        [100.0 + i for i in range(40)],
        index=dates,
    )
    ohlc = pd.DataFrame({
        "high": close + 1.0,
        "low": close - 1.0,
        "close": close,
    })

    kwargs = {
        "ohlc": ohlc,
        "period": 14,
        "symbol": "^GSPC",
        "as_of_date": date(2026, 12, 18),
        "cache": cache,
        "ttl_seconds": 1800,
    }

    first_result = service.calculate_adx(**kwargs)
    second_result = service.calculate_adx(**kwargs)

    assert first_result == second_result
    assert len(cache) == 1


def test_adx_zero_ttl_does_not_cache(
    service: CalculationService,
    cache: dict,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=40)
    close = pd.Series(
        [100.0 + i for i in range(40)],
        index=dates,
    )
    ohlc = pd.DataFrame({
        "high": close + 1.0,
        "low": close - 1.0,
        "close": close,
    })

    result = service.calculate_adx(
        ohlc,
        14,
        "^GSPC",
        date(2026, 12, 18),
        cache,
        0,
    )

    assert result["adx"] > 0.0
    assert cache == {}

def test_adx_rejects_insufficient_history(
    service: CalculationService,
    cache: dict,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=20)
    close = pd.Series(
        [100.0 + i for i in range(20)],
        index=dates,
    )
    ohlc = pd.DataFrame({
        "high": close + 1.0,
        "low": close - 1.0,
        "close": close,
    })

    with pytest.raises(ValueError, match="Insufficient OHLC history"):
        service.calculate_adx(
            ohlc,
            14,
            "^GSPC",
            date(2026, 12, 18),
            cache,
            1800,
        )

def test_adx_accepts_minimum_required_history(
    service: CalculationService,
    cache: dict,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=28)
    close = pd.Series(
        [100.0 + i for i in range(28)],
        index=dates,
    )
    ohlc = pd.DataFrame({
        "high": close + 1.0,
        "low": close - 1.0,
        "close": close,
    })

    result = service.calculate_adx(
        ohlc,
        14,
        "^GSPC",
        date(2026, 12, 18),
        cache,
        1800,
    )

    assert set(result) == {"adx", "plus_di", "minus_di"}
    assert all(pd.notna(value) for value in result.values())

@pytest.mark.parametrize(
    "period, ttl, symbol",
    [
        (0, 1800, "^GSPC"),
        (-1, 1800, "^GSPC"),
        (14, -1, "^GSPC"),
        (14, 1800, ""),
    ],
)
def test_adx_rejects_invalid_inputs(
    service: CalculationService,
    cache: dict,
    period: int,
    ttl: int,
    symbol: str,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=40)
    close = pd.Series(
        [100.0 + i for i in range(40)],
        index=dates,
    )
    ohlc = pd.DataFrame({
        "high": close + 1.0,
        "low": close - 1.0,
        "close": close,
    })

    with pytest.raises(ValueError):
        service.calculate_adx(
            ohlc,
            period,
            symbol,
            date(2026, 12, 18),
            cache,
            ttl,
        )


@pytest.mark.parametrize(
    "ohlc",
    [
        pd.DataFrame(),
        pd.DataFrame({"high": [101.0], "low": [99.0]}),
    ],
)
def test_adx_rejects_invalid_ohlc_columns(
    service: CalculationService,
    cache: dict,
    ohlc: pd.DataFrame,
) -> None:
    with pytest.raises(ValueError):
        service.calculate_adx(
            ohlc,
            14,
            "^GSPC",
            date(2026, 12, 18),
            cache,
            1800,
        )

def test_adx_returns_zero_for_flat_market(
    service: CalculationService,
    cache: dict,
) -> None:
    """Verify a flat market produces zero ADX and directional indicators."""
    dates = pd.bdate_range(
        end="2026-12-18",
        periods=60,
    )

    ohlc = pd.DataFrame(
        {
            "high": [100.0] * 60,
            "low": [100.0] * 60,
            "close": [100.0] * 60,
        },
        index=dates,
    )

    result = service.calculate_adx(
        ohlc=ohlc,
        period=14,
        symbol="^GSPC",
        as_of_date=date(2026, 12, 18),
        cache=cache,
        ttl_seconds=1800,
    )

    assert result["adx"] == pytest.approx(0.0)
    assert result["plus_di"] == pytest.approx(0.0)
    assert result["minus_di"] == pytest.approx(0.0)

def test_calculates_positive_percentage_difference(
    service: CalculationService,
) -> None:
    result = service.calculate_percentage_difference(105.0, 100.0)

    assert result == pytest.approx(5.0)


def test_calculates_negative_percentage_difference(
    service: CalculationService,
) -> None:
    result = service.calculate_percentage_difference(95.0, 100.0)

    assert result == pytest.approx(-5.0)


def test_calculates_zero_percentage_difference(
    service: CalculationService,
) -> None:
    result = service.calculate_percentage_difference(100.0, 100.0)

    assert result == pytest.approx(0.0)


def test_rejects_zero_reference_value(
    service: CalculationService,
) -> None:
    with pytest.raises(ValueError, match="Reference value cannot be zero"):
        service.calculate_percentage_difference(105.0, 0.0)


@pytest.mark.parametrize(
    "value, reference_value",
    [
        (float("nan"), 100.0),
        (100.0, float("inf")),
    ],
)
def test_rejects_non_finite_values(
    service: CalculationService,
    value: float,
    reference_value: float,
) -> None:
    with pytest.raises(ValueError, match="Values must be finite"):
        service.calculate_percentage_difference(value, reference_value)

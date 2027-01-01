
from datetime import date

import pytest
import pandas as pd
from pathlib import Path

import yaml
from engine.regime.signals.trend import TrendSignal
from engine.regime.evaluation_context import EvaluationContext


def make_trend_config() -> dict:
    """Load the production Trend configuration for signal tests."""
    config_path = (
        Path(__file__).resolve().parents[4]
        / "src"
        / "config"
        / "signals"
        / "trend.yaml"
    )

    with config_path.open("r", encoding="utf-8") as config_file:
        config = yaml.safe_load(config_file)

    trend_config = config["trend"]
    trend_config["inputs"] = ["SPY"]

    return trend_config

def make_evaluation_context() -> EvaluationContext:
    """Create an independent evaluation context for TrendSignal tests."""
    return EvaluationContext(
        as_of_date=date(2026, 12, 18),
        calculation_cache_config={
            "enabled": True,
            "default_ttl_seconds": 1800,
            "calculations": {
                "sma": {
                    "ttl_seconds": 1800,
                },
            },
        },
    )


def make_trend_data(
    proxy: str = "SPY",
    current: float = 105.0,
) -> dict:
    """
    Create 250 trading days of closing prices.

    The first 249 observations are 100.0. The final observation
    is the supplied current price.
    """
    dates = pd.bdate_range(
        end="2026-12-18",
        periods=250,
    )

    prices = [100.0] * 249 + [current]

    return {
        "closes": pd.DataFrame(
            {proxy: prices},
            index=dates,
        ),
        "ohlc": pd.DataFrame(),
    }

def make_trend_ohlc(
    periods: int = 250,
    direction: str = "bullish",
) -> pd.DataFrame:
    """
    Create synthetic OHLC data for ADX testing.

    Args:
        periods: Number of trading observations.
        direction: Direction of the price series ("bullish" or "bearish").

    Returns:
        DataFrame containing high, low, and close columns.
    """
    dates = pd.bdate_range(
        end="2026-12-18",
        periods=periods,
    )

    if direction == "bullish":
        close = [100.0 + i for i in range(periods)]
    elif direction == "bearish":
        close = [max(100.0 - (i * 0.2), 1.0) for i in range(periods)]
    else:
        raise ValueError(f"Unsupported direction: {direction}")

    return pd.DataFrame(
        {
            "high": [value + 1.0 for value in close],
            "low": [value - 1.0 for value in close],
            "close": close,
        },
        index=dates,
    )

def test_trend_signal_accepts_configured_rule_weights():
    """Accept valid component and individual rule weights."""
    scoring = {
        "components": {
            "moving_averages": {
                "weight": 0.40,
                "rules": {
                    "price_vs_sma200": {"weight": 0.35},
                    "sma50_vs_sma200": {"weight": 0.30},
                    "price_vs_sma50": {"weight": 0.20},
                    "sma50_slope": {"weight": 0.15},
                },
            },
            "price_structure": {"weight": 0.35},
            "adx": {"weight": 0.25},
        }
    }

    signal = TrendSignal({"scoring": scoring})

    assert signal.scoring_config == scoring


@pytest.mark.parametrize(
    "rule_weights",
    [
        (0.35, 0.30, 0.20, 0.20),
        (0.35, 0.30, 0.20, 0.10),
        (-0.10, 0.30, 0.40, 0.40),
        (0.35, 0.30, 0.35, None),
        (0.35, 0.30, 0.35, True),
        (0.35, 0.30, 0.35, float("nan")),
    ],
)
def test_trend_signal_rejects_invalid_rule_weights(rule_weights):
    """Reject invalid individual rule weights."""
    price_sma200, sma50_sma200, price_sma50, sma50_slope = rule_weights

    scoring = {
        "components": {
            "moving_averages": {
                "weight": 0.40,
                "rules": {
                    "price_vs_sma200": {"weight": price_sma200},
                    "sma50_vs_sma200": {"weight": sma50_sma200},
                    "price_vs_sma50": {"weight": price_sma50},
                    "sma50_slope": {"weight": sma50_slope},
                },
            },
            "price_structure": {"weight": 0.35},
            "adx": {"weight": 0.25},
        }
    }

    with pytest.raises(ValueError):
        TrendSignal({"scoring": scoring})

def test_trend_signal_accepts_configured_scoring_weights():
    scoring = {
        "components": {
            "moving_averages": {"weight": 0.50},
            "price_structure": {"weight": 0.30},
            "adx": {"weight": 0.20},
        },
    }

    signal = TrendSignal({"scoring": scoring})

    assert signal.scoring_config == scoring


@pytest.mark.parametrize(
    "weights",
    [
        (0.50, 0.30, 0.30),   # Sum exceeds 1.0
        (0.50, 0.20, 0.20),   # Sum below 1.0
        (-0.10, 0.60, 0.50),  # Negative weight
        (0.50, 0.50, None),  # Missing weight
        (0.50, 0.50, True),  # Boolean weight
        (0.50, 0.50, float("nan")),  # Non-finite weight
    ],
)
def test_trend_signal_rejects_invalid_scoring_weights(weights):
    moving_averages, price_structure, adx = weights

    scoring = {
        "components": {
            "moving_averages": {"weight": moving_averages},
            "price_structure": {"weight": price_structure},
            "adx": {"weight": adx},
        },
    }

    with pytest.raises(ValueError):
        TrendSignal({"scoring": scoring})


def test_trend_signal_rejects_missing_scoring_component():
    scoring = {
        "components": {
            "moving_averages": {"weight": 0.60},
            "price_structure": {"weight": 0.40},
        },
    }

    with pytest.raises(
        ValueError,
        match="Missing Trend scoring component: adx",
    ):
        TrendSignal({"scoring": scoring})

def test_trend_signal_bullish():
    signal = TrendSignal(make_trend_config())
    data = make_trend_data(current=105.0)

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["status"] == "bullish"
    assert result["value"] == 105.0


def test_trend_signal_neutral():
    signal = TrendSignal(make_trend_config())
    data = make_trend_data(current=100.0)

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["status"] == "neutral"
    assert result["value"] == 100.0


def test_trend_signal_bearish():
    signal = TrendSignal(make_trend_config())
    data = make_trend_data(current=95.0)

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["status"] == "bearish"
    assert result["value"] == 95.0

def test_trend_signal_neutral_between_moving_averages():
    signal = TrendSignal(make_trend_config())

    dates = pd.bdate_range(
        end="2026-12-18",
        periods=250,
    )
    prices = [100.0] * 150 + [110.0] * 99 + [105.0]

    data = {
        "closes": pd.DataFrame(
            {"SPY": prices},
            index=dates,
        ),
        "ohlc": pd.DataFrame(),
    }

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["status"] == "neutral"
    assert result["dma50"] == pytest.approx(109.9)
    assert result["dma200"] == pytest.approx(104.975)

def test_trend_signal_uses_configured_proxy():
    config = make_trend_config()
    config["inputs"] = ["VTI"]
    signal = TrendSignal(config)

    assert signal.name == "trend"

    data = make_trend_data(
        proxy="VTI",
        current=105.0,
    )

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["proxy"] == "VTI"
    assert result["status"] == "bullish"

def test_trend_signal_returns_explainable_evidence():
    signal = TrendSignal(make_trend_config())
    data = make_trend_data(current=105.0)

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    evidence = result["evidence"]

    assert evidence["raw_inputs"]["current"] == 105.0
    assert evidence["calculated_values"]["dma50"] == pytest.approx(100.1)
    assert evidence["calculated_values"]["dma200"] == pytest.approx(100.025)
    assert evidence["calculated_values"]["price_vs_sma200_pct"] == pytest.approx(
        ((105.0 - 100.025) / 100.025) * 100.0
    )
    assert "rule" in evidence
    assert "why" in evidence

def test_trend_signal_evidence_shows_comparison_result():
    signal = TrendSignal(make_trend_config())
    data = make_trend_data(current=105.0)

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    comparison = result["evidence"]["comparison"]

    assert comparison["proxy"] == "SPY"
    assert comparison["current"] == 105.0
    assert comparison["sma50"] == pytest.approx(100.1)
    assert comparison["sma200"] == pytest.approx(100.025)
    assert comparison["status"] == "BULLISH"

def test_trend_signal_why_explains_status():
    signal = TrendSignal(make_trend_config())
    data = make_trend_data(current=105.0)

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    why = result["evidence"]["why"]

    assert "SPY current price is 105" in why
    assert "50-day SMA is 100.1" in why
    assert "200-day SMA is 100.025" in why
    assert "price is bullish" in why

def test_trend_signal_uses_closing_price_history():
    config = make_trend_config()
    config["inputs"] = ["^GSPC"]
    signal = TrendSignal(config)

    data = make_trend_data(
        proxy="^GSPC",
        current=6000.0,
    )

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["proxy"] == "^GSPC"
    assert result["value"] == 6000.0
    assert result["status"] == "bullish"
    assert result["dma50"] == pytest.approx(218.0)
    assert result["dma200"] == pytest.approx(129.5)

def test_trend_signal_identifies_pivot_high():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [100, 103, 110, 106, 104, 102, 101],
            "low":   [95,  97,  99,  98,  96,  95,  94],
            "close": [98,  101, 108, 104, 102, 100,  99],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

	# Exercise pivot identification through the calculation service.
    result = make_evaluation_context().calculation_service.calculate_pivots(
		ohlc=ohlc,
		price_structure_config=signal.price_structure_config,
	)

    assert len(result["swing_highs"]) == 1
    assert result["swing_highs"][0]["price"] == 110
    assert result["swing_highs"][0]["date"] == ohlc.index[2]
    assert result["swing_highs"][0]["confirmation_date"] == ohlc.index[4]


def test_trend_signal_identifies_pivot_low():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [105, 103, 101, 102, 104, 106, 107],
            "low":   [100,  97,  90,  93,  95,  97,  98],
            "close": [103, 100,  92,  99, 101, 103, 104],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    # Exercise pivot identification through the calculation service.
    result = make_evaluation_context().calculation_service.calculate_pivots(
		ohlc=ohlc,
		price_structure_config=signal.price_structure_config,
	)

    assert len(result["swing_lows"]) == 1
    assert result["swing_lows"][0]["price"] == 90
    assert result["swing_lows"][0]["date"] == ohlc.index[2]
    assert result["swing_lows"][0]["confirmation_date"] == ohlc.index[4]


def test_trend_signal_requires_two_subsequent_days_for_confirmation():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [100, 103, 110, 106],
            "low":   [95,  97,  99,  98],
            "close": [98, 101, 108, 104],
        },
        index=pd.date_range("2026-01-01", periods=4),
    )

	# Exercise pivot identification through the calculation service.
    result = make_evaluation_context().calculation_service.calculate_pivots(
		ohlc=ohlc,
		price_structure_config=signal.price_structure_config,
	)

    assert result["swing_highs"] == []


def test_trend_signal_excludes_unconfirmed_pivot_at_end():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [100, 103, 106, 108, 115],
            "low":   [95,  97,  99, 101, 105],
            "close": [98, 101, 104, 106, 113],
        },
        index=pd.date_range("2026-01-01", periods=5),
    )

    # Exercise pivot identification through the calculation service.
    result = make_evaluation_context().calculation_service.calculate_pivots(
		ohlc=ohlc,
		price_structure_config=signal.price_structure_config,
	)

    assert result["swing_highs"] == []
    assert result["swing_lows"] == []


def test_trend_signal_returns_empty_pivots_with_insufficient_history():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [100, 103, 110],
            "low":   [95,  97,  90],
            "close": [98, 101, 108],
        },
        index=pd.date_range("2026-01-01", periods=3),
    )

    # Exercise pivot identification through the calculation service.
    result = make_evaluation_context().calculation_service.calculate_pivots(
		ohlc=ohlc,
		price_structure_config=signal.price_structure_config,
	)

    assert result == {
        "swing_highs": [],
        "swing_lows": [],
    }

def test_trend_signal_returns_empty_pivots_when_ohlc_columns_are_missing():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "close": [100, 103, 110, 106, 104, 102, 101],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    # Exercise pivot identification through the calculation service.
    result = make_evaluation_context().calculation_service.calculate_pivots(
		ohlc=ohlc,
		price_structure_config=signal.price_structure_config,
	)

    assert result == {
        "swing_highs": [],
        "swing_lows": [],
    }

def test_trend_signal_returns_empty_pivots_for_empty_ohlc():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(columns=["high", "low"])

	# Exercise pivot identification through the calculation service.
    result = make_evaluation_context().calculation_service.calculate_pivots(
		ohlc=ohlc,
		price_structure_config=signal.price_structure_config,
	)

    assert result == {
        "swing_highs": [],
        "swing_lows": [],
    }

def test_trend_signal_rejects_invalid_pivot_days():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 0,
            "confirmation_days": 2,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [100, 103, 110, 106, 104, 102, 101],
            "low":   [95,  97,  99,  98,  96,  95,  94],
            "close": [98,  101, 108, 104, 102, 100,  99],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    with pytest.raises(ValueError, match="pivot_days"):
        make_evaluation_context().calculation_service.calculate_pivots(
			ohlc=ohlc,
			price_structure_config=signal.price_structure_config,
		)

def test_trend_signal_rejects_invalid_confirmation_days():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 0,
            "lookback_days": 60,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [100, 103, 110, 106, 104, 102, 101],
            "low":   [95,  97,  99,  98,  96,  95,  94],
            "close": [98,  101, 108, 104, 102, 100,  99],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    with pytest.raises(ValueError, match="confirmation_days"):
        make_evaluation_context().calculation_service.calculate_pivots(
			ohlc=ohlc,
			price_structure_config=signal.price_structure_config,
		)

def test_trend_signal_rejects_invalid_lookback_days():
    signal = TrendSignal({
        "price_structure": {
            "pivot_days": 2,
            "confirmation_days": 2,
            "lookback_days": 0,
        }
    })

    ohlc = pd.DataFrame(
        {
            "high":  [100, 103, 110, 106, 104, 102, 101],
            "low":   [95,  97,  99,  98,  96,  95,  94],
            "close": [98,  101, 108, 104, 102, 100,  99],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    with pytest.raises(ValueError, match="lookback_days"):
        make_evaluation_context().calculation_service.calculate_pivots(
			ohlc=ohlc,
			price_structure_config=signal.price_structure_config,
		)

def test_trend_signal_accepts_sufficient_swing_points():
    signal = TrendSignal({
        "price_structure": {
            "minimum_swing_points": 3,
        }
    })

    pivots = {
        "swing_highs": [
            {"date": "2026-01-01", "price": 110.0},
            {"date": "2026-01-05", "price": 115.0},
            {"date": "2026-01-09", "price": 120.0},
        ],
        "swing_lows": [
            {"date": "2026-01-03", "price": 100.0},
            {"date": "2026-01-07", "price": 105.0},
            {"date": "2026-01-11", "price": 110.0},
        ],
    }

    assert make_evaluation_context().calculation_service.has_sufficient_swing_points(
        pivots=pivots,
        price_structure_config=signal.price_structure_config,
    ) is True

def test_trend_signal_rejects_insufficient_swing_lows():
    signal = TrendSignal({
        "price_structure": {
            "minimum_swing_points": 3,
        }
    })

    pivots = {
        "swing_highs": [
            {"date": "2026-01-01", "price": 110.0},
            {"date": "2026-01-05", "price": 115.0},
            {"date": "2026-01-09", "price": 120.0},
        ],
        "swing_lows": [
            {"date": "2026-01-03", "price": 100.0},
            {"date": "2026-01-07", "price": 105.0},
        ],
    }

    assert make_evaluation_context().calculation_service.has_sufficient_swing_points(
        pivots=pivots,
        price_structure_config=signal.price_structure_config,
    ) is False

def test_trend_signal_rejects_insufficient_swing_highs():
    signal = TrendSignal({
        "price_structure": {
            "minimum_swing_points": 3,
        }
    })

    pivots = {
        "swing_highs": [
            {"date": "2026-01-01", "price": 110.0},
            {"date": "2026-01-05", "price": 115.0},
        ],
        "swing_lows": [
            {"date": "2026-01-03", "price": 100.0},
            {"date": "2026-01-07", "price": 105.0},
            {"date": "2026-01-11", "price": 110.0},
        ],
    }

    assert make_evaluation_context().calculation_service.has_sufficient_swing_points(
        pivots=pivots,
        price_structure_config=signal.price_structure_config,
    ) is False

def test_trend_signal_rejects_invalid_minimum_swing_points():
    signal = TrendSignal({
        "price_structure": {
            "minimum_swing_points": 0,
        }
    })

    pivots = {
        "swing_highs": [],
        "swing_lows": [],
    }

    with pytest.raises(ValueError, match="minimum_swing_points"):
        make_evaluation_context().calculation_service.has_sufficient_swing_points(
            pivots=pivots,
            price_structure_config=signal.price_structure_config,
        )

def test_trend_signal_identifies_rising_swing_highs():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 110.0},
        {"date": "2026-01-05", "price": 115.0},
        {"date": "2026-01-09", "price": 120.0},
    ]

    result = make_evaluation_context().calculation_service.analyze_swing_direction(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "direction": "rising",
        "rising_count": 2,
        "falling_count": 0,
        "comparison_count": 2,
    }

def test_trend_signal_identifies_falling_swing_lows():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 110.0},
        {"date": "2026-01-05", "price": 105.0},
        {"date": "2026-01-09", "price": 100.0},
    ]

    result = make_evaluation_context().calculation_service.analyze_swing_direction(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "direction": "falling",
        "rising_count": 0,
        "falling_count": 2,
        "comparison_count": 2,
    }

def test_trend_signal_identifies_mixed_swing_direction():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 110.0},
        {"date": "2026-01-05", "price": 115.0},
        {"date": "2026-01-09", "price": 112.0},
    ]

    result = make_evaluation_context().calculation_service.analyze_swing_direction(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "direction": "mixed",
        "rising_count": 1,
        "falling_count": 1,
        "comparison_count": 2,
    }

def test_trend_signal_treats_unchanged_swing_prices_as_mixed():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 110.0},
        {"date": "2026-01-05", "price": 110.0},
        {"date": "2026-01-09", "price": 115.0},
    ]

    result = make_evaluation_context().calculation_service.analyze_swing_direction(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "direction": "mixed",
        "rising_count": 1,
        "falling_count": 0,
        "comparison_count": 2,
    }

def test_trend_signal_classifies_rising_highs_and_lows_as_bullish():
    signal = TrendSignal()

    swing_highs = [
        {"price": 100.0},
        {"price": 102.0},
        {"price": 104.0},
        {"price": 106.0},
    ]

    swing_lows = [
        {"price": 95.0},
        {"price": 97.0},
        {"price": 99.0},
        {"price": 101.0},
    ]
    result = make_evaluation_context().calculation_service.classify_price_structure(
        swing_high_points=swing_highs,
        swing_low_points=swing_lows,
        price_structure_config=signal.price_structure_config,
    )

    assert result == "bullish"

def test_trend_signal_classifies_falling_highs_and_lows_as_bearish():
    signal = TrendSignal()

    swing_highs = [
        {"price": 106.0},
        {"price": 104.0},
        {"price": 102.0},
        {"price": 100.0},
    ]

    swing_lows = [
        {"price": 101.0},
        {"price": 99.0},
        {"price": 97.0},
        {"price": 95.0},
    ]

    result = make_evaluation_context().calculation_service.classify_price_structure(
        swing_high_points=swing_highs,
        swing_low_points=swing_lows,
        price_structure_config=signal.price_structure_config,
    )

    assert result == "bearish"

def test_trend_signal_classifies_unchanged_highs_and_lows_as_neutral():
    signal = TrendSignal()

    swing_highs = [
        {"price": 100.0},
        {"price": 100.0},
        {"price": 100.0},
        {"price": 100.0},
    ]

    swing_lows = [
        {"price": 95.0},
        {"price": 95.0},
        {"price": 95.0},
        {"price": 95.0},
    ]

    result = make_evaluation_context().calculation_service.classify_price_structure(
        swing_high_points=swing_highs,
        swing_low_points=swing_lows,
        price_structure_config=signal.price_structure_config,
    )

    assert result == "neutral"

def test_trend_signal_classifies_conflicting_highs_and_lows_as_mixed():
    signal = TrendSignal()

    swing_highs = [
        {"price": 100.0},
        {"price": 102.0},
        {"price": 104.0},
        {"price": 106.0},
    ]

    swing_lows = [
        {"price": 101.0},
        {"price": 99.0},
        {"price": 97.0},
        {"price": 95.0},
    ]

    result = make_evaluation_context().calculation_service.classify_price_structure(
        swing_high_points=swing_highs,
        swing_low_points=swing_lows,
        price_structure_config=signal.price_structure_config,
    )

    assert result == "mixed"

def test_trend_signal_classifies_mixed_swing_highs_as_mixed():
    signal = TrendSignal()

    swing_highs = [
        {"price": 100.0},
        {"price": 102.0},
        {"price": 101.0},
        {"price": 103.0},
    ]

    swing_lows = [
        {"price": 95.0},
        {"price": 97.0},
        {"price": 99.0},
        {"price": 101.0},
    ]
    result = make_evaluation_context().calculation_service.classify_price_structure(
        swing_high_points=swing_highs,
        swing_low_points=swing_lows,
        price_structure_config=signal.price_structure_config,
    )

    assert result == "mixed"

def test_trend_signal_calculates_75_percent_rising_consistency():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 100.0},
        {"date": "2026-01-05", "price": 110.0},
        {"date": "2026-01-09", "price": 105.0},
        {"date": "2026-01-13", "price": 115.0},
        {"date": "2026-01-17", "price": 120.0},
    ]

    result = make_evaluation_context().calculation_service.calculate_directional_consistency(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "rising_pct": 75.0,
        "falling_pct": 25.0,
    }

def test_trend_signal_calculates_75_percent_falling_consistency():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 120.0},
        {"date": "2026-01-05", "price": 110.0},
        {"date": "2026-01-09", "price": 115.0},
        {"date": "2026-01-13", "price": 105.0},
        {"date": "2026-01-17", "price": 100.0},
    ]

    result = make_evaluation_context().calculation_service.calculate_directional_consistency(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "rising_pct": 25.0,
        "falling_pct": 75.0,
    }

def test_trend_signal_calculates_equal_directional_consistency():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 100.0},
        {"date": "2026-01-05", "price": 110.0},
        {"date": "2026-01-09", "price": 105.0},
        {"date": "2026-01-13", "price": 115.0},
        {"date": "2026-01-17", "price": 110.0},
    ]

    result = make_evaluation_context().calculation_service.calculate_directional_consistency(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "rising_pct": 50.0,
        "falling_pct": 50.0,
    }

def test_trend_signal_returns_none_consistency_with_insufficient_points():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 100.0},
    ]

    result = make_evaluation_context().calculation_service.calculate_directional_consistency(
        swing_points=swing_points,
        price_structure_config=signal.price_structure_config,
    )

    assert result == {
        "rising_pct": None,
        "falling_pct": None,
    }

def test_classify_directional_consistency_at_rising_threshold():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        }
    })

    swing_points = [
        {"price": 100.0},
        {"price": 102.0},
        {"price": 104.0},
        {"price": 106.0},
        {"price": 105.0},
    ]

    assert (
        make_evaluation_context().calculation_service.classify_directional_consistency(
            swing_points,
            price_structure_config={
                "directional_consistency_threshold": 75,
            },
        )
        == "rising"
    )

def test_classify_directional_consistency_at_falling_threshold():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        }
    })

    swing_points = [
        {"price": 106.0},
        {"price": 104.0},
        {"price": 102.0},
        {"price": 100.0},
        {"price": 101.0},
    ]
    assert (
        make_evaluation_context().calculation_service.classify_directional_consistency(
            swing_points,
            price_structure_config={
                "directional_consistency_threshold": 75,
            },
        )
        == "falling"
    )

def test_classify_directional_consistency_below_threshold():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        }
    })

    swing_points = [
        {"price": 100.0},
        {"price": 102.0},
        {"price": 101.0},
        {"price": 103.0},
        {"price": 102.0},
    ]

    assert (
        make_evaluation_context().calculation_service.classify_directional_consistency(
            swing_points,
            price_structure_config={
                "directional_consistency_threshold": 75,
            },
        )
        == "mixed"
    )

def test_classify_directional_consistency_just_below_threshold():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        }
    })

    swing_points = [
        {"price": 100.0}
    ]

    for index in range(199):
        previous_price = swing_points[-1]["price"]

        if index < 149:
            next_price = previous_price + 1.0
        else:
            next_price = previous_price - 1.0

        swing_points.append({"price": next_price})

    assert (
        make_evaluation_context().calculation_service.classify_directional_consistency(
            swing_points,
            price_structure_config={
                "directional_consistency_threshold": 75,
            },
        )
        == "mixed"
    )

def test_classify_directional_consistency_with_insufficient_data():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        }
    })

    swing_points = [
        {"price": 100.0},
    ]

    assert (
        make_evaluation_context().calculation_service.classify_directional_consistency(
            swing_points,
            price_structure_config={
                "directional_consistency_threshold": 75,
            },
        )
        == "insufficient_data"
    )

def test_calculate_swing_magnitude_very_small():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 100.3},
        {"price": 100.6},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(0.299551346)
    assert result["classification"] == "very_small"
    assert result["movement_count"] == 2


def test_calculate_swing_magnitude_small():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 101.0},
        {"price": 102.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(0.995049505)
    assert result["classification"] == "small"


def test_calculate_swing_magnitude_moderate():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 102.0},
        {"price": 104.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(1.980392157)
    assert result["classification"] == "moderate"


def test_calculate_swing_magnitude_large():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 104.0},
        {"price": 108.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(3.923076923)
    assert result["classification"] == "large"


def test_calculate_swing_magnitude_very_large():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 106.0},
        {"price": 112.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(5.830188679)
    assert result["classification"] == "very_large"


def test_calculate_swing_magnitude_with_insufficient_data():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
    ])

    assert result == {
        "average_magnitude_pct": None,
        "classification": "insufficient_data",
        "movement_count": 0,
    }


def test_calculate_swing_magnitude_uses_absolute_changes():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 98.0},
        {"price": 100.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(2.020408163265306)
    assert result["classification"] == "moderate"


def test_calculate_swing_magnitude_rejects_zero_price():
    calculation_service = make_evaluation_context().calculation_service

    with pytest.raises(ValueError, match="positive numeric"):
        calculation_service.calculate_swing_magnitude([
            {"price": 100.0},
            {"price": 0.0},
        ])

def test_calculate_swing_magnitude_at_0_5_percent():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 100.5},
    ])

    assert result["average_magnitude_pct"] == 0.5
    assert result["classification"] == "small"


def test_calculate_swing_magnitude_at_1_5_percent():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 101.5},
    ])

    assert result["average_magnitude_pct"] == 1.5
    assert result["classification"] == "moderate"


def test_calculate_swing_magnitude_at_3_percent():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 103.0},
    ])

    assert result["average_magnitude_pct"] == 3.0
    assert result["classification"] == "large"


def test_calculate_swing_magnitude_at_5_percent():
    calculation_service = make_evaluation_context().calculation_service

    result = calculation_service.calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 105.0},
    ])

    assert result["average_magnitude_pct"] == 5.0
    assert result["classification"] == "large"

def test_calculate_directional_score_for_rising_swings():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        },
    })
    calculation_service = make_evaluation_context().calculation_service

    result = signal._calculate_directional_score(
        swing_points=[
            {"price": 100},
            {"price": 102},
            {"price": 104},
            {"price": 106},
            {"price": 105},
        ],
        calculation_service=calculation_service,
    )

    assert result["direction"] == "rising"
    assert result["score"] == 87.5


def test_calculate_directional_score_for_falling_swings():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        },
    })
    calculation_service = make_evaluation_context().calculation_service

    result = signal._calculate_directional_score(
        swing_points=[
            {"price": 106},
            {"price": 104},
            {"price": 102},
            {"price": 100},
            {"price": 101},
        ],
        calculation_service=calculation_service,
    )

    assert result["direction"] == "falling"
    assert result["score"] == 12.5


def test_calculate_directional_score_returns_none_for_mixed_swings():
    signal = TrendSignal()
    calculation_service = make_evaluation_context().calculation_service

    result = signal._calculate_directional_score(
        swing_points=[
            {"price": 100},
            {"price": 102},
            {"price": 101},
            {"price": 103},
            {"price": 102},
        ],
        calculation_service=calculation_service,
    )

    assert result["direction"] == "mixed"
    assert result["score"] is None

def test_calculate_directional_score_returns_none_for_unchanged_swings():
    signal = TrendSignal()
    calculation_service = make_evaluation_context().calculation_service

    result = signal._calculate_directional_score(
        swing_points=[
            {"price": 100},
            {"price": 100},
            {"price": 100},
        ],
        calculation_service=calculation_service,
    )

    assert result["direction"] == "unchanged"
    assert result["score"] is None

@pytest.mark.parametrize(
    ("classification", "expected_score"),
    [
        ("very_small", 10),
        ("small", 30),
        ("moderate", 50),
        ("large", 75),
        ("very_large", 95),
    ],
)
def test_score_swing_magnitude(
    classification,
    expected_score,
):
    signal = TrendSignal()

    result = signal._score_swing_magnitude({
        "classification": classification,
    })

    assert result == expected_score


def test_score_swing_magnitude_returns_none_for_insufficient_data():
    signal = TrendSignal()

    result = signal._score_swing_magnitude({
        "classification": "insufficient_data",
    })

    assert result is None


def test_score_swing_magnitude_rejects_invalid_classification():
    signal = TrendSignal()

    with pytest.raises(
        ValueError,
        match="Invalid swing magnitude classification",
    ):
        signal._score_swing_magnitude({
            "classification": "unknown",
        })


@pytest.mark.parametrize(
    ("directional_score", "magnitude_classification", "expected_score"),
    [
        (87.5, "very_small", 57.5),
        (87.5, "small", 72.5),
        (87.5, "moderate", 87.5),
        (87.5, "large", 100.0),
        (87.5, "very_large", 100.0),
        (12.5, "large", 0.0),
    ],
)
def test_calculate_price_structure_score(
    directional_score,
    magnitude_classification,
    expected_score,
):
    signal = TrendSignal()

    result = signal._calculate_price_structure_score(
        {
            "direction": "rising" if directional_score > 50 else "falling",
            "score": directional_score,
        },
        {
            "classification": magnitude_classification,
        },
    )

    assert result == expected_score


def test_calculate_price_structure_score_returns_none_for_missing_directional_score():
    signal = TrendSignal()

    result = signal._calculate_price_structure_score(
        {
            "direction": "mixed",
            "score": None,
        },
        {
            "classification": "large",
        },
    )

    assert result is None


def test_calculate_price_structure_score_returns_none_for_insufficient_magnitude():
    signal = TrendSignal()

    result = signal._calculate_price_structure_score(
        {
            "direction": "rising",
            "score": 87.5,
        },
        {
            "classification": "insufficient_data",
        },
    )

    assert result is None



def test_evaluate_returns_equal_weighted_price_structure_score(monkeypatch):
    config = make_trend_config()
    config["price_structure"].update({
        "directional_consistency_threshold": 75,
        "minimum_swing_points": 3,
    })
    signal = TrendSignal(config)

    pivots = {
        "swing_highs": [
            {"price": 100.0},
            {"price": 102.0},
            {"price": 104.0},
            {"price": 106.0},
            {"price": 105.0},
        ],
        "swing_lows": [
            {"price": 100.0},
            {"price": 104.0},
            {"price": 108.0},
            {"price": 112.0},
            {"price": 111.0},
        ],
    }

    # Use the evaluation's calculation service as the pivot
    # calculation boundary, returning the controlled test pivots.
    context = make_evaluation_context()

    monkeypatch.setattr(
        context.calculation_service,
        "calculate_pivots",
        lambda ohlc, price_structure_config=None: pivots,
    )

    monkeypatch.setattr(
        context.calculation_service,
        "detect_structure_breaks",
        lambda ohlc, pivots, price_structure, price_structure_config=None: {
            "bos": {
                "direction": "bullish",
                "level": 110.0,
                "pivot_date": "2026-12-10",
                "break_date": "2026-12-15",
                "close": 112.0,
            },
            "choch": None,
        },
    )
    data = make_trend_data(current=600.0)

    result = signal.evaluate(
        data,
        context=context,
    )
    price_structure = result["price_structure"]

    assert price_structure["status"] == "bullish"
    assert price_structure["score"] == pytest.approx(93.75)
    assert price_structure["structure_breaks"]["bos"]["direction"] == "bullish"
    assert price_structure["structure_breaks"]["choch"] is None


def test_evaluate_returns_no_price_structure_score_for_conflicting_swings(
    monkeypatch,
):
    config = make_trend_config()
    config["price_structure"].update({
        "directional_consistency_threshold": 75,
        "minimum_swing_points": 3,
    })
    signal = TrendSignal(config)

    pivots = {
        "swing_highs": [
            {"price": 100.0},
            {"price": 102.0},
            {"price": 104.0},
            {"price": 106.0},
            {"price": 105.0},
        ],
        "swing_lows": [
            {"price": 112.0},
            {"price": 108.0},
            {"price": 104.0},
            {"price": 100.0},
            {"price": 101.0},
        ],
    }

    # Mock the shared calculation service so this test controls
    # the swing points used by price-structure analysis.
    context = make_evaluation_context()

    monkeypatch.setattr(
        context.calculation_service,
        "calculate_pivots",
        lambda ohlc, price_structure_config=None: pivots,
    )

    detected_breaks = {
        "bos": None,
        "choch": {
            "direction": "bearish",
            "level": 104.0,
            "pivot_date": "2026-12-10",
            "break_date": "2026-12-15",
            "close": 102.0,
        },
    }

    detection_calls = []

    def mock_detect_structure_breaks(
        ohlc,
        pivots,
        price_structure,
        price_structure_config=None,
    ):
        detection_calls.append(price_structure)
        return detected_breaks

    monkeypatch.setattr(
        context.calculation_service,
        "detect_structure_breaks",
        mock_detect_structure_breaks,
    )

    data = make_trend_data(current=600.0)

    result = signal.evaluate(
        data,
        context=context,
    )

    price_structure = result["price_structure"]

    assert price_structure["status"] == "mixed"
    assert price_structure["score"] is None
    assert detection_calls == ["mixed"]
    assert price_structure["structure_breaks"]["choch"] == (
        detected_breaks["choch"]
    )
def test_evaluate_returns_no_price_structure_score_with_insufficient_swings(
    monkeypatch,
):
    config = make_trend_config()
    config["price_structure"].update({
        "directional_consistency_threshold": 75,
        "minimum_swing_points": 3,
    })
    signal = TrendSignal(config)

    pivots = {
        "swing_highs": [
            {"price": 100.0},
            {"price": 102.0},
        ],
        "swing_lows": [
            {"price": 100.0},
            {"price": 104.0},
            {"price": 108.0},
        ],
    }

    # Use the evaluation-scoped calculation service as the pivot
    # calculation boundary, returning controlled test pivots.
    context = make_evaluation_context()

    monkeypatch.setattr(
        context.calculation_service,
        "calculate_pivots",
        lambda ohlc, price_structure_config=None: pivots,
    )

    data = make_trend_data(current=600.0)

    result = signal.evaluate(
        data,
        context=context,
    )

    price_structure = result["price_structure"]

    assert price_structure["status"] == "insufficient_data"
    assert price_structure["score"] is None

@pytest.mark.parametrize(
    ("direction", "expected_status"),
    [
        ("bullish", "bullish"),
        ("bearish", "bearish"),
    ],
)
def test_adx_measures_strength_independently_of_direction(
    direction: str,
    expected_status: str,
) -> None:
    """Verify ADX measures trend strength without determining direction."""
    data = make_trend_data()
    ohlc = make_trend_ohlc(direction=direction)

    data["ohlc"] = ohlc
    data["closes"]["SPY"] = ohlc["close"].values

    config = make_trend_config()
    config["inputs"] = ["SPY"]
    config["adx"]["period"] = 14
    signal = TrendSignal(config)

    result = signal.evaluate(
        data=data,
        context=make_evaluation_context(),
    )

    assert result["status"] == expected_status
    assert result["adx"]["value"] is not None
    assert result["adx"]["value"] > 25
    assert result["adx"]["strength"] in ("strong", "very_strong")
    assert result["adx"]["plus_di"] is not None
    assert result["adx"]["minus_di"] is not None

def test_adx_failure_does_not_prevent_trend_evaluation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify ADX failure does not interrupt moving-average classification."""
    data = make_trend_data()
    ohlc = make_trend_ohlc(direction="bullish")

    data["ohlc"] = ohlc
    data["closes"]["SPY"] = ohlc["close"].values

    config = make_trend_config()
    config["inputs"] = ["SPY"]
    config["adx"]["period"] = 14
    signal = TrendSignal(config)

    def fail_adx(*args: object, **kwargs: object) -> dict[str, float]:
        raise ValueError("Simulated ADX calculation failure.")
    context = make_evaluation_context()

    monkeypatch.setattr(
        context.calculation_service,
        "calculate_adx",
        fail_adx,
    )

    result = signal.evaluate(
        data=data,
        context=context,
    )

    assert result["status"] == "bullish"
    assert result["adx"]["value"] is None
    assert result["adx"]["strength"] == "insufficient_data"

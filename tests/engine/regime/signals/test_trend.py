
import pytest
import pandas as pd
from engine.regime.signals.trend import TrendSignal


def test_trend_signal_bullish():
    signal = TrendSignal()

    result = signal.evaluate(
        {
            "current": 105,
            "dma50": 100,
            "dma200": 100,
        }
    )

    assert result["status"] == "bullish"


def test_trend_signal_neutral():
    signal = TrendSignal()

    result = signal.evaluate(
        {
            "current": 100,
            "dma50": 100,
            "dma200": 100,
        }
    )

    assert result["status"] == "neutral"


def test_trend_signal_bearish():
    signal = TrendSignal()

    result = signal.evaluate(
        {
            "current": 95,
            "dma50": 100,
            "dma200": 100,
        }
    )

    assert result["status"] == "bearish"

def test_trend_signal_neutral_between_moving_averages():
    signal = TrendSignal()

    result = signal.evaluate(
        {
            "current": 105,
            "dma50": 110,
            "dma200": 100,
        }
    )

    assert result["status"] == "neutral"   

def test_trend_signal_uses_configured_proxy():
    signal = TrendSignal(
        {
            "inputs": ["VTI"],
        }
    )

    assert signal.name == "trend"

    result = signal.evaluate(
        {
            "current": 105,
            "dma50": 100,
            "dma200": 100,
        }
    )

    assert result["proxy"] == "VTI"
    assert result["status"] == "bullish"

def test_trend_signal_returns_explainable_evidence():
    signal = TrendSignal()

    result = signal.evaluate(
        {
            "current": 105,
            "dma50": 100,
            "dma200": 100,
        }
    )

    assert "evidence" in result
    assert result["evidence"]["raw_inputs"]["current"] == 105
    assert result["evidence"]["calculated_values"]["dma50"] == 100
    assert result["evidence"]["calculated_values"]["dma200"] == 100
    assert "rule" in result["evidence"]
    assert "why" in result["evidence"]

def test_trend_signal_evidence_shows_comparison_result():
    signal = TrendSignal(
        {
            "inputs": ["SPY"],
        }
    )

    result = signal.evaluate(
        {
            "current": 105,
            "dma50": 100,
            "dma200": 102,
        }
    )

    evidence = result["evidence"]

    assert evidence["comparison"]["proxy"] == "SPY"
    assert evidence["comparison"]["current"] == 105
    assert evidence["comparison"]["sma50"] == 100
    assert evidence["comparison"]["sma200"] == 102
    assert evidence["comparison"]["status"] == "BULLISH"

def test_trend_signal_why_explains_status():
    signal = TrendSignal()

    result = signal.evaluate(
        {
            "current": 105,
            "dma50": 100,
            "dma200": 102,
        }
    )

    why = result["evidence"]["why"]

    assert "SPY current price is 105" in why
    assert "50-day SMA is 100" in why
    assert "200-day SMA is 102" in why
    assert "price is bullish" in why
	
def test_trend_signal_uses_normalized_engine_input():
    signal = TrendSignal(
        {
            "inputs": ["^GSPC"],
        }
    )

    result = signal.evaluate(
        {
            "latest": {"^GSPC": 6000},
            "dma50": {"^GSPC": 5900},
            "dma200": {"^GSPC": 5700},
            "ohlc": pd.DataFrame(),
        }
    )

    assert result["proxy"] == "^GSPC"
    assert result["value"] == 6000
    assert result["status"] == "bullish"
	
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
            "high": [100, 103, 110, 106, 104, 102, 101],
            "low":  [95,  97,  99,  98,  96,  95,  94],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    result = signal._identify_pivots(ohlc)

    assert len(result["swing_highs"]) == 1
    assert result["swing_highs"][0]["price"] == 110
    assert result["swing_highs"][0]["date"] == ohlc.index[2]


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
            "high": [105, 103, 101, 102, 104, 106, 107],
            "low":  [100,  97,  90,  93,  95,  97,  98],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    result = signal._identify_pivots(ohlc)

    assert len(result["swing_lows"]) == 1
    assert result["swing_lows"][0]["price"] == 90
    assert result["swing_lows"][0]["date"] == ohlc.index[2]
	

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
            "high": [100, 103, 110, 106],
            "low":  [95,  97,  99,  98],
        },
        index=pd.date_range("2026-01-01", periods=4),
    )

    result = signal._identify_pivots(ohlc)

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
            "high": [100, 103, 106, 108, 115],
            "low":  [95,  97,  99, 101, 105],
        },
        index=pd.date_range("2026-01-01", periods=5),
    )

    result = signal._identify_pivots(ohlc)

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
            "high": [100, 103, 110],
            "low":  [95,  97,  90],
        },
        index=pd.date_range("2026-01-01", periods=3),
    )

    result = signal._identify_pivots(ohlc)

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

    result = signal._identify_pivots(ohlc)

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

    result = signal._identify_pivots(ohlc)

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
            "high": [100, 103, 110, 106, 104, 102, 101],
            "low":  [95,  97,  99,  98,  96,  95,  94],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    with pytest.raises(ValueError, match="pivot_days"):
        signal._identify_pivots(ohlc)
		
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
            "high": [100, 103, 110, 106, 104, 102, 101],
            "low":  [95,  97,  99,  98,  96,  95,  94],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    with pytest.raises(ValueError, match="confirmation_days"):
        signal._identify_pivots(ohlc)
		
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
            "high": [100, 103, 110, 106, 104, 102, 101],
            "low":  [95,  97,  99,  98,  96,  95,  94],
        },
        index=pd.date_range("2026-01-01", periods=7),
    )

    with pytest.raises(ValueError, match="lookback_days"):
        signal._identify_pivots(ohlc)
		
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

    assert signal._has_sufficient_swing_points(pivots) is True
	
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

    assert signal._has_sufficient_swing_points(pivots) is False	
	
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

    assert signal._has_sufficient_swing_points(pivots) is False	
	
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
        signal._has_sufficient_swing_points(pivots)
		
def test_trend_signal_identifies_rising_swing_highs():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 110.0},
        {"date": "2026-01-05", "price": 115.0},
        {"date": "2026-01-09", "price": 120.0},
    ]

    result = signal._analyze_swing_direction(swing_points)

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

    result = signal._analyze_swing_direction(swing_points)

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

    result = signal._analyze_swing_direction(swing_points)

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

    result = signal._analyze_swing_direction(swing_points)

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
    result = signal._classify_price_structure(
        swing_highs,
        swing_lows,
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

    result = signal._classify_price_structure(
        swing_highs,
        swing_lows,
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

    result = signal._classify_price_structure(
        swing_highs,
        swing_lows,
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

    result = signal._classify_price_structure(
        swing_highs,
        swing_lows,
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
    result = signal._classify_price_structure(
        swing_highs,
        swing_lows,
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

    result = signal._calculate_directional_consistency(swing_points)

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

    result = signal._calculate_directional_consistency(swing_points)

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

    result = signal._calculate_directional_consistency(swing_points)

    assert result == {
        "rising_pct": 50.0,
        "falling_pct": 50.0,
    }
	
def test_trend_signal_returns_none_consistency_with_insufficient_points():
    signal = TrendSignal()

    swing_points = [
        {"date": "2026-01-01", "price": 100.0},
    ]

    result = signal._calculate_directional_consistency(swing_points)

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
        signal._classify_directional_consistency(swing_points)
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
        signal._classify_directional_consistency(swing_points)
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
        signal._classify_directional_consistency(swing_points)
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
        signal._classify_directional_consistency(swing_points)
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
        signal._classify_directional_consistency(swing_points)
        == "insufficient_data"
    )
	
def test_calculate_swing_magnitude_very_small():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 100.3},
        {"price": 100.6},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(0.299551346)
    assert result["classification"] == "very_small"
    assert result["movement_count"] == 2


def test_calculate_swing_magnitude_small():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 101.0},
        {"price": 102.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(0.995049505)
    assert result["classification"] == "small"


def test_calculate_swing_magnitude_moderate():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 102.0},
        {"price": 104.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(1.980392157)
    assert result["classification"] == "moderate"


def test_calculate_swing_magnitude_large():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 104.0},
        {"price": 108.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(3.923076923)
    assert result["classification"] == "large"


def test_calculate_swing_magnitude_very_large():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 106.0},
        {"price": 112.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(5.830188679)
    assert result["classification"] == "very_large"


def test_calculate_swing_magnitude_with_insufficient_data():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
    ])

    assert result == {
        "average_magnitude_pct": None,
        "classification": "insufficient_data",
        "movement_count": 0,
    }


def test_calculate_swing_magnitude_uses_absolute_changes():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 98.0},
        {"price": 100.0},
    ])

    assert result["average_magnitude_pct"] == pytest.approx(2.020408163265306)
    assert result["classification"] == "moderate"


def test_calculate_swing_magnitude_rejects_zero_price():
    signal = TrendSignal()

    with pytest.raises(ValueError, match="positive numeric"):
        signal._calculate_swing_magnitude([
            {"price": 100.0},
            {"price": 0.0},
        ])
		
def test_calculate_swing_magnitude_at_0_5_percent():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 100.5},
    ])

    assert result["average_magnitude_pct"] == 0.5
    assert result["classification"] == "small"


def test_calculate_swing_magnitude_at_1_5_percent():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 101.5},
    ])

    assert result["average_magnitude_pct"] == 1.5
    assert result["classification"] == "moderate"


def test_calculate_swing_magnitude_at_3_percent():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
        {"price": 100.0},
        {"price": 103.0},
    ])

    assert result["average_magnitude_pct"] == 3.0
    assert result["classification"] == "large"


def test_calculate_swing_magnitude_at_5_percent():
    signal = TrendSignal()

    result = signal._calculate_swing_magnitude([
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

    result = signal._calculate_directional_score([
        {"price": 100},
        {"price": 102},
        {"price": 104},
        {"price": 106},
        {"price": 105},
    ])

    assert result["direction"] == "rising"
    assert result["score"] == 87.5


def test_calculate_directional_score_for_falling_swings():
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
        },
    })

    result = signal._calculate_directional_score([
        {"price": 106},
        {"price": 104},
        {"price": 102},
        {"price": 100},
        {"price": 101},
    ])

    assert result["direction"] == "falling"
    assert result["score"] == 12.5


def test_calculate_directional_score_returns_none_for_mixed_swings():
    signal = TrendSignal()

    result = signal._calculate_directional_score([
        {"price": 100},
        {"price": 102},
        {"price": 101},
        {"price": 103},
        {"price": 102},
    ])

    assert result["direction"] == "mixed"
    assert result["score"] is None


def test_calculate_directional_score_returns_none_for_unchanged_swings():
    signal = TrendSignal()

    result = signal._calculate_directional_score([
        {"price": 100},
        {"price": 100},
        {"price": 100},
    ])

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
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
            "minimum_swing_points": 3,
        }
    })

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

    monkeypatch.setattr(
        signal,
        "_identify_pivots",
        lambda ohlc: pivots,
    )

    result = signal.evaluate({
        "latest": {"SPY": 600.0},
        "dma50": {"SPY": 590.0},
        "dma200": {"SPY": 580.0},
        "ohlc": pd.DataFrame(),
    })

    price_structure = result["price_structure"]

    assert price_structure["status"] == "bullish"
    assert price_structure["score"] == pytest.approx(93.75)


def test_evaluate_returns_no_price_structure_score_for_conflicting_swings(
    monkeypatch,
):
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
            "minimum_swing_points": 3,
        }
    })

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

    monkeypatch.setattr(
        signal,
        "_identify_pivots",
        lambda ohlc: pivots,
    )

    result = signal.evaluate({
        "latest": {"SPY": 600.0},
        "dma50": {"SPY": 590.0},
        "dma200": {"SPY": 580.0},
        "ohlc": pd.DataFrame(),
    })

    price_structure = result["price_structure"]

    assert price_structure["status"] == "mixed"
    assert price_structure["score"] is None

def test_evaluate_returns_no_price_structure_score_with_insufficient_swings(
    monkeypatch,
):
    signal = TrendSignal({
        "price_structure": {
            "directional_consistency_threshold": 75,
            "minimum_swing_points": 3,
        }
    })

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

    monkeypatch.setattr(
        signal,
        "_identify_pivots",
        lambda ohlc: pivots,
    )

    result = signal.evaluate({
        "latest": {"SPY": 600.0},
        "dma50": {"SPY": 590.0},
        "dma200": {"SPY": 580.0},
        "ohlc": pd.DataFrame(),
    })

    price_structure = result["price_structure"]

    assert price_structure["status"] == "insufficient_data"
    assert price_structure["score"] is None


import pandas as pd
import pytest

from services.price_structure_analyzer import PriceStructureAnalyzer


@pytest.fixture
def analyzer() -> PriceStructureAnalyzer:
    return PriceStructureAnalyzer()


def make_ohlc(
    closes: list[float],
    highs: list[float] | None = None,
    lows: list[float] | None = None,
) -> pd.DataFrame:
    """Create chronological OHLC observations for structure-break tests."""
    index = pd.date_range("2026-01-01", periods=len(closes), freq="B")

    return pd.DataFrame(
        {
            "high": highs or [close + 1 for close in closes],
            "low": lows or [close - 1 for close in closes],
            "close": closes,
        },
        index=index,
    )


def test_identifies_five_day_pivots_and_confirmation_dates() -> None:
    """Confirm pivots require five observations on each side."""
    analyzer = PriceStructureAnalyzer(
        {
            "pivot_days": 5,
            "confirmation_days": 5,
            "lookback_days": 60,
        }
    )

    dates = pd.bdate_range("2026-01-01", periods=15)

    highs = [101.0] * 15
    lows = [99.0] * 15

    # Candidate pivot at index 5: five observations on either side.
    highs[5] = 110.0
    lows[5] = 90.0

    ohlc = pd.DataFrame(
        {
            "high": highs,
            "low": lows,
            "close": [100.0] * 15,
        },
        index=dates,
    )

    result = analyzer.identify_pivots(ohlc)

    assert result["swing_highs"] == [
        {
            "date": dates[5],
            "price": 110.0,
            "confirmation_date": dates[10],
        }
    ]

    assert result["swing_lows"] == [
        {
            "date": dates[5],
            "price": 90.0,
            "confirmation_date": dates[10],
        }
    ]

def test_does_not_report_pivot_before_five_future_observations() -> None:
    """Require all five future observations before confirming a pivot."""
    analyzer = PriceStructureAnalyzer(
        {
            "pivot_days": 5,
            "confirmation_days": 5,
            "lookback_days": 60,
        }
    )

    dates = pd.bdate_range("2026-01-01", periods=11)

    highs = [101.0] * 11
    lows = [99.0] * 11

    # Candidate pivot at index 5.
    highs[5] = 110.0
    lows[5] = 90.0

    ohlc = pd.DataFrame(
        {
            "high": highs,
            "low": lows,
            "close": [100.0] * 11,
        },
        index=dates,
    )

    # Four future observations are insufficient.
    incomplete_result = analyzer.identify_pivots(
        ohlc.iloc[:10]
    )

    assert incomplete_result["swing_highs"] == []
    assert incomplete_result["swing_lows"] == []

    # The fifth future observation confirms both pivots.
    complete_result = analyzer.identify_pivots(ohlc)

    assert complete_result["swing_highs"] == [
        {
            "date": dates[5],
            "price": 110.0,
            "confirmation_date": dates[10],
        }
    ]

    assert complete_result["swing_lows"] == [
        {
            "date": dates[5],
            "price": 90.0,
            "confirmation_date": dates[10],
        }
    ]

def test_returns_empty_events_for_non_directional_structure(
    analyzer: PriceStructureAnalyzer,
) -> None:
    ohlc = make_ohlc([100, 101, 102])
    pivots = {"swing_highs": [], "swing_lows": []}

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "mixed",
    )

    assert result == {
        "bos": None,
        "choch": None,
    }


@pytest.mark.parametrize(
    "price_structure",
    ["neutral", "mixed", "insufficient_data"],
)
def test_suppresses_events_without_directional_structure(
    analyzer: PriceStructureAnalyzer,
    price_structure: str,
) -> None:
    ohlc = make_ohlc([100, 101, 102])
    pivots = {"swing_highs": [], "swing_lows": []}

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        price_structure,
    )

    assert result == {
        "bos": None,
        "choch": None,
    }

def test_detects_bullish_bos(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        [95, 96, 97, 98, 99, 100, 103, 105]
    )

    pivots = {
        "swing_highs": [
            {
                "date": dates[1],
                "price": 100.0,
                "confirmation_date": dates[2],
            },
            {
                "date": dates[3],
                "price": 102.0,
                "confirmation_date": dates[4],
            },
            {
                "date": dates[5],
                "price": 104.0,
                "confirmation_date": dates[6],
            },
        ],
        "swing_lows": [
            {
                "date": dates[1],
                "price": 90.0,
                "confirmation_date": dates[2],
            },
            {
                "date": dates[3],
                "price": 92.0,
                "confirmation_date": dates[4],
            },
            {
                "date": dates[5],
                "price": 94.0,
                "confirmation_date": dates[6],
            },
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bullish"
    assert result["bos"]["level"] == 104.0
    assert result["bos"]["break_date"] == dates[7]
    assert result["choch"] is None

def test_does_not_repeat_bullish_bos_while_price_stays_above_level(
    analyzer: PriceStructureAnalyzer,
) -> None:
    """Do not repeat BoS while consecutive closes remain above the level."""
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        [95, 96, 97, 98, 99, 101, 103, 105]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 100.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 102.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 104.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 90.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 92.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 94.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bullish"
    assert result["bos"]["level"] == 104.0
    assert result["bos"]["break_date"] == dates[7]
    assert result["choch"] is None

def test_detects_new_bullish_bos_after_price_recrosses_level(
    analyzer: PriceStructureAnalyzer,
) -> None:
    """Detect a new BoS when price recrosses a previously broken level."""
    dates = pd.bdate_range("2026-01-01", periods=9)

    ohlc = make_ohlc(
        [95, 96, 97, 98, 99, 101, 105, 103, 106]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 100.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 102.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 104.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 90.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 92.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 94.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bullish"
    assert result["bos"]["level"] == 104.0
    assert result["bos"]["break_date"] == dates[8]
    assert result["choch"] is None

def test_bullish_bos_uses_latest_swing_high_not_highest(
    analyzer: PriceStructureAnalyzer,
) -> None:
    """Use the latest confirmed swing high, not the highest historical one."""
    dates = pd.bdate_range("2026-01-01", periods=11)

    ohlc = make_ohlc(
        [95, 96, 97, 98, 99, 100, 101, 102, 103, 107, 109]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[0], "price": 110.0, "confirmation_date": dates[1]},
            {"date": dates[2], "price": 102.0, "confirmation_date": dates[3]},
            {"date": dates[4], "price": 104.0, "confirmation_date": dates[5]},
            {"date": dates[6], "price": 106.0, "confirmation_date": dates[7]},
            {"date": dates[8], "price": 108.0, "confirmation_date": dates[9]},
        ],
        "swing_lows": [
            {"date": dates[0], "price": 90.0, "confirmation_date": dates[1]},
            {"date": dates[2], "price": 92.0, "confirmation_date": dates[3]},
            {"date": dates[4], "price": 94.0, "confirmation_date": dates[5]},
            {"date": dates[6], "price": 96.0, "confirmation_date": dates[7]},
            {"date": dates[8], "price": 98.0, "confirmation_date": dates[9]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["bos"] is not None
    assert result["bos"]["level"] == 108.0
    assert result["bos"]["break_date"] == dates[10]
    assert result["choch"] is None

def test_detects_bos_on_pivot_confirmation_date(
    analyzer: PriceStructureAnalyzer,
) -> None:
    """Allow a break on the date its reference pivot is confirmed."""
    dates = pd.bdate_range("2026-01-01", periods=7)

    ohlc = make_ohlc(
        [95, 96, 97, 98, 99, 100, 105]
    )

    pivots = {
        "swing_highs": [
            {
                "date": dates[1],
                "price": 100.0,
                "confirmation_date": dates[2],
            },
            {
                "date": dates[3],
                "price": 102.0,
                "confirmation_date": dates[4],
            },
            {
                "date": dates[5],
                "price": 104.0,
                "confirmation_date": dates[6],
            },
        ],
        "swing_lows": [
            {
                "date": dates[1],
                "price": 90.0,
                "confirmation_date": dates[2],
            },
            {
                "date": dates[3],
                "price": 92.0,
                "confirmation_date": dates[4],
            },
            {
                "date": dates[5],
                "price": 94.0,
                "confirmation_date": dates[6],
            },
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bullish"
    assert result["bos"]["level"] == 104.0
    assert result["bos"]["break_date"] == dates[6]
    assert result["choch"] is None

def test_detects_bearish_choch(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        [95, 96, 97, 98, 99, 100, 95, 93]
    )

    pivots = {
        "swing_highs": [
            {
                "date": dates[1],
                "price": 97.0,
                "confirmation_date": dates[2],
            },
            {
                "date": dates[3],
                "price": 99.0,
                "confirmation_date": dates[4],
            },
            {
                "date": dates[5],
                "price": 101.0,
                "confirmation_date": dates[6],
            },
        ],
        "swing_lows": [
            {
                "date": dates[1],
                "price": 90.0,
                "confirmation_date": dates[2],
            },
            {
                "date": dates[3],
                "price": 92.0,
                "confirmation_date": dates[4],
            },
            {
                "date": dates[5],
                "price": 94.0,
                "confirmation_date": dates[6],
            },
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["choch"] is not None
    assert result["choch"]["direction"] == "bearish"
    assert result["choch"]["level"] == 94.0
    assert result["choch"]["break_date"] == dates[7]
    assert result["choch"]["close"] == 93.0
    assert result["bos"] is None


def test_detects_bearish_bos(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        [105, 104, 103, 102, 101, 100, 100, 95]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 105.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 103.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 101.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 103.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 101.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 99.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bearish",
    )

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bearish"
    assert result["bos"]["level"] == 99.0
    assert result["bos"]["break_date"] == dates[7]
    assert result["bos"]["close"] == 95.0
    assert result["choch"] is None

def test_does_not_repeat_bearish_bos_while_price_stays_below_level(
    analyzer: PriceStructureAnalyzer,
) -> None:
    """Do not repeat BoS while consecutive closes remain below the level."""
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        [105, 104, 103, 102, 101, 99, 97, 95]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 110.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 108.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 106.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 103.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 101.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 99.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bearish",
    )

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bearish"
    assert result["bos"]["level"] == 99.0
    assert result["bos"]["break_date"] == dates[6]
    assert result["choch"] is None

def test_detects_new_bearish_bos_after_price_recrosses_level(
    analyzer: PriceStructureAnalyzer,
) -> None:
    """Detect a new BoS when price recrosses a previously broken level."""
    dates = pd.bdate_range("2026-01-01", periods=9)

    ohlc = make_ohlc(
		[105, 104, 103, 102, 101, 99, 95, 101, 94]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 110.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 108.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 106.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 103.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 101.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 99.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bearish",
    )

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bearish"
    assert result["bos"]["level"] == 99.0
    assert result["bos"]["break_date"] == dates[8]
    assert result["choch"] is None

def test_bearish_bos_uses_latest_swing_low_not_lowest(
    analyzer: PriceStructureAnalyzer,
) -> None:
    """Use the latest confirmed swing low, not the lowest historical one."""
    dates = pd.bdate_range("2026-01-01", periods=11)

    ohlc = make_ohlc(
        [115, 114, 113, 112, 111, 110, 109, 108, 107, 106, 104.5]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[0], "price": 120.0, "confirmation_date": dates[1]},
            {"date": dates[2], "price": 118.0, "confirmation_date": dates[3]},
            {"date": dates[4], "price": 116.0, "confirmation_date": dates[5]},
            {"date": dates[6], "price": 114.0, "confirmation_date": dates[7]},
            {"date": dates[8], "price": 115.0, "confirmation_date": dates[9]},
        ],
        "swing_lows": [
            {"date": dates[0], "price": 110.0, "confirmation_date": dates[1]},
            {"date": dates[2], "price": 108.0, "confirmation_date": dates[3]},
            {"date": dates[4], "price": 106.0, "confirmation_date": dates[5]},
            {"date": dates[6], "price": 104.0, "confirmation_date": dates[7]},
            {"date": dates[8], "price": 105.0, "confirmation_date": dates[9]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bearish",
    )

    assert result["bos"] is not None
    assert result["bos"]["level"] == 105.0
    assert result["bos"]["break_date"] == dates[10]
    assert result["bos"]["close"] == 104.5
    assert result["choch"] is None

def test_detects_bullish_choch(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        [105, 104, 103, 102, 101, 100, 101, 104]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 105.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 103.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 101.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 103.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 101.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 99.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bearish",
    )

    assert result["choch"] is not None
    assert result["choch"]["direction"] == "bullish"
    assert result["choch"]["level"] == 101.0
    assert result["choch"]["break_date"] == dates[7]
    assert result["choch"]["close"] == 104.0
    assert result["bos"] is None

def test_wick_above_level_does_not_trigger_bullish_bos(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        closes=[95, 96, 97, 98, 99, 100, 100, 100],
        highs=[96, 97, 98, 99, 100, 101, 104, 102],
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 97.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 99.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 101.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 95.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 97.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 99.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["bos"] is None
    assert result["choch"] is None

def test_does_not_detect_break_before_pivot_confirmation(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=9)

    ohlc = make_ohlc(
        [95, 96, 97, 98, 99, 100, 99, 100.5, 100.6]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 97.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 99.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 101.0, "confirmation_date": dates[6]},
            {"date": dates[6], "price": 100.0, "confirmation_date": dates[8]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 90.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 92.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 94.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["bos"] is None
    assert result["choch"] is None

def test_wick_below_level_does_not_trigger_bearish_bos(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=8)

    ohlc = make_ohlc(
        closes=[105, 104, 103, 102, 101, 100, 100, 100],
        lows=[104, 103, 102, 101, 100, 99, 96, 98],
    )

    pivots = {
        "swing_highs": [
            {"date": dates[1], "price": 105.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 103.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 101.0, "confirmation_date": dates[6]},
        ],
        "swing_lows": [
            {"date": dates[1], "price": 103.0, "confirmation_date": dates[2]},
            {"date": dates[3], "price": 101.0, "confirmation_date": dates[4]},
            {"date": dates[5], "price": 99.0, "confirmation_date": dates[6]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bearish",
    )

    assert result["bos"] is None
    assert result["choch"] is None

def test_suppresses_break_on_structure_reestablishment_day(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=11)

    ohlc = make_ohlc(
        [100, 101, 102, 103, 95, 93, 92, 91, 90, 85, 84]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[0], "price": 100.0, "confirmation_date": dates[1]},
            {"date": dates[1], "price": 102.0, "confirmation_date": dates[2]},
            {"date": dates[2], "price": 104.0, "confirmation_date": dates[3]},
            {"date": dates[6], "price": 102.0, "confirmation_date": dates[7]},
            {"date": dates[7], "price": 100.0, "confirmation_date": dates[8]},
            {"date": dates[8], "price": 98.0, "confirmation_date": dates[9]},
        ],
        "swing_lows": [
            {"date": dates[0], "price": 90.0, "confirmation_date": dates[1]},
            {"date": dates[1], "price": 92.0, "confirmation_date": dates[2]},
            {"date": dates[2], "price": 94.0, "confirmation_date": dates[3]},
            {"date": dates[6], "price": 92.0, "confirmation_date": dates[7]},
            {"date": dates[7], "price": 90.0, "confirmation_date": dates[8]},
            {"date": dates[8], "price": 88.0, "confirmation_date": dates[9]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["choch"] is not None
    assert result["choch"]["direction"] == "bearish"
    assert result["choch"]["level"] == 94.0
    assert result["choch"]["break_date"] == dates[5]
    assert result["choch"]["close"] == 93.0
    assert result["bos"] is None


def test_resumes_break_detection_after_structure_reestablishment(
    analyzer: PriceStructureAnalyzer,
) -> None:
    dates = pd.bdate_range("2026-01-01", periods=11)

    ohlc = make_ohlc(
        [100, 101, 102, 103, 95, 93, 92, 91, 90, 90, 85]
    )

    pivots = {
        "swing_highs": [
            {"date": dates[0], "price": 100.0, "confirmation_date": dates[1]},
            {"date": dates[1], "price": 102.0, "confirmation_date": dates[2]},
            {"date": dates[2], "price": 104.0, "confirmation_date": dates[3]},
            {"date": dates[6], "price": 102.0, "confirmation_date": dates[7]},
            {"date": dates[7], "price": 100.0, "confirmation_date": dates[8]},
            {"date": dates[8], "price": 98.0, "confirmation_date": dates[9]},
        ],
        "swing_lows": [
            {"date": dates[0], "price": 90.0, "confirmation_date": dates[1]},
            {"date": dates[1], "price": 92.0, "confirmation_date": dates[2]},
            {"date": dates[2], "price": 94.0, "confirmation_date": dates[3]},
            {"date": dates[6], "price": 92.0, "confirmation_date": dates[7]},
            {"date": dates[7], "price": 90.0, "confirmation_date": dates[8]},
            {"date": dates[8], "price": 88.0, "confirmation_date": dates[9]},
        ],
    }

    result = analyzer.detect_price_structure_breaks(
        ohlc,
        pivots,
        "bullish",
    )

    assert result["choch"] is not None
    assert result["choch"]["direction"] == "bearish"
    assert result["choch"]["break_date"] == dates[5]

    assert result["bos"] is not None
    assert result["bos"]["direction"] == "bearish"
    assert result["bos"]["level"] == 88.0
    assert result["bos"]["break_date"] == dates[10]
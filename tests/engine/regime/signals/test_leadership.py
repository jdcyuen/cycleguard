
"""
Module: test_leadership.py
Purpose: Test LeadershipSignal classification, input validation,
         and explainable evidence.

Coverage:
    - Strong, Weak, and Mixed leadership.
    - Multiple configured inputs.
    - Empty configuration.
    - Missing individual market inputs.
    - Explainable calculation evidence.
"""

from datetime import date

import pandas as pd

from engine.regime.evaluation_context import EvaluationContext
from engine.regime.signals.leadership import LeadershipSignal


def make_evaluation_context() -> EvaluationContext:
    """
    Create an independent evaluation context for leadership tests.

    Inputs:
        None.

    Output:
        EvaluationContext: Context with SMA calculation caching enabled.
    """
    return EvaluationContext(
        as_of_date=date(2026, 12, 18),
        calculation_cache_config={
            "enabled": True,
            "default_ttl_seconds": 1800,
            "calculations": {
                "sma": {"ttl_seconds": 1800},
            },
        },
    )


def make_leadership_data(
    latest: dict[str, float],
    sma50: dict[str, float],
) -> dict:
    """
    Build historical market data with specified SMA50 values.

    Inputs:
        latest: Latest prices keyed by proxy symbol.
        sma50: Target 50-day SMA values keyed by proxy symbol.

    Output:
        dict: Market data containing latest prices and historical closes.

    Notes:
        The first 49 observations are calculated so the 50-day average
        equals the requested SMA50 after including the latest price.
    """
    closes = {}

    for symbol, current_price in latest.items():
        target_sma = sma50[symbol]

        # Solve for the first 49 observations so the resulting
        # 50-day average equals the requested target SMA.
        prior_price = (
            50 * target_sma - current_price
        ) / 49

        closes[symbol] = (
            [prior_price] * 49 + [current_price]
        )

    dates = pd.bdate_range(
        end="2026-12-18",
        periods=50,
    )

    return {
        "latest": latest,
        "closes": pd.DataFrame(closes, index=dates),
    }


def test_leadership_signal_strong():
    """
    Verify Strong classification when all inputs exceed SMA50.

    Inputs:
        None.

    Output:
        None. Assertions verify status and counts.
    """
    signal = LeadershipSignal({"inputs": ["QQQ", "SMH"]})

    result = signal.evaluate(
        make_leadership_data(
            latest={"QQQ": 110, "SMH": 120},
            sma50={"QQQ": 100, "SMH": 100},
        ),
        context=make_evaluation_context(),
    )

    assert result["name"] == "leadership"
    assert result["status"] == "Strong"
    assert result["above_50"] == 2
    assert result["total"] == 2


def test_leadership_signal_weak():
    """
    Verify Weak classification when no inputs exceed SMA50.

    Inputs:
        None.

    Output:
        None. Assertions verify status and counts.
    """
    signal = LeadershipSignal({"inputs": ["QQQ", "SMH"]})

    result = signal.evaluate(
        make_leadership_data(
            latest={"QQQ": 90, "SMH": 95},
            sma50={"QQQ": 100, "SMH": 100},
        ),
        context=make_evaluation_context(),
    )

    assert result["status"] == "Weak"
    assert result["above_50"] == 0
    assert result["total"] == 2


def test_leadership_signal_mixed():
    """
    Verify Mixed classification when only some inputs exceed SMA50.

    Inputs:
        None.

    Output:
        None. Assertions verify status and counts.
    """
    signal = LeadershipSignal({"inputs": ["QQQ", "SMH"]})

    result = signal.evaluate(
        make_leadership_data(
            latest={"QQQ": 110, "SMH": 95},
            sma50={"QQQ": 100, "SMH": 100},
        ),
        context=make_evaluation_context(),
    )

    assert result["status"] == "Mixed"
    assert result["above_50"] == 1
    assert result["total"] == 2


def test_leadership_signal_supports_multiple_inputs():
    """
    Verify leadership evaluation supports more than two inputs.

    Inputs:
        None.

    Output:
        None. Assertions verify all four configured inputs.
    """
    signal = LeadershipSignal(
        {"inputs": ["QQQ", "SMH", "IWM", "XLF"]}
    )

    result = signal.evaluate(
        make_leadership_data(
            latest={
                "QQQ": 110,
                "SMH": 120,
                "IWM": 105,
                "XLF": 90,
            },
            sma50={
                "QQQ": 100,
                "SMH": 100,
                "IWM": 100,
                "XLF": 100,
            },
        ),
        context=make_evaluation_context(),
    )

    assert result["status"] == "Mixed"
    assert result["above_50"] == 3
    assert result["total"] == 4


def test_leadership_signal_unknown_when_no_inputs():
    """
    Verify Unknown classification when no inputs are configured.

    Inputs:
        None.

    Output:
        None. Assertions verify Unknown status.
    """
    signal = LeadershipSignal({"inputs": []})

    result = signal.evaluate(
        {"latest": {}, "closes": pd.DataFrame()},
        context=make_evaluation_context(),
    )

    assert result["status"] == "Unknown"


def test_leadership_signal_ignores_missing_inputs():
    """
    Verify unavailable individual proxies are skipped.

    Inputs:
        None.

    Output:
        None. Assertions verify remaining valid inputs are evaluated.
    """
    signal = LeadershipSignal(
        {"inputs": ["QQQ", "SMH", "IWM"]}
    )

    result = signal.evaluate(
        make_leadership_data(
            latest={"QQQ": 110, "SMH": 90},
            sma50={"QQQ": 100, "SMH": 100},
        ),
        context=make_evaluation_context(),
    )

    assert result["status"] == "Mixed"
    assert result["above_50"] == 1
    assert result["total"] == 2


def test_leadership_signal_returns_explainable_evidence():
    """
    Verify leadership results contain complete calculation evidence.

    Inputs:
        None.

    Output:
        None. Assertions verify raw inputs and calculated values.
    """
    signal = LeadershipSignal({"inputs": ["QQQ", "SMH"]})

    result = signal.evaluate(
        make_leadership_data(
            latest={"QQQ": 110, "SMH": 95},
            sma50={"QQQ": 100, "SMH": 100},
        ),
        context=make_evaluation_context(),
    )

    assert "evidence" in result

    evidence = result["evidence"]

    assert evidence["raw_inputs"]["latest"]["QQQ"] == 110
    assert evidence["raw_inputs"]["latest"]["SMH"] == 95
    assert evidence["raw_inputs"]["dma50"]["QQQ"] == 100
    assert evidence["raw_inputs"]["dma50"]["SMH"] == 100

    assert evidence["calculated_values"]["above_50"] == 1
    assert evidence["calculated_values"]["total"] == 2
    assert evidence["calculated_values"]["status"] == "Mixed"

    assert "rule" in evidence
    assert "why" in evidence


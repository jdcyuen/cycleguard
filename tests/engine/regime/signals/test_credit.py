
"""
Module: test_credit.py
Purpose: Test CreditSignal classification, validation, and evidence.

Coverage:
    - Healthy credit conditions.
    - Stressed credit conditions.
    - Invalid configuration.
    - Missing market data.
    - Explainable calculation evidence.
"""

from datetime import date

import pandas as pd

from engine.regime.evaluation_context import EvaluationContext
from engine.regime.signals.credit import CreditSignal


def make_evaluation_context() -> EvaluationContext:
    """
    Create an independent evaluation context for credit tests.

    Inputs:
        None.

    Output:
        EvaluationContext: Test context with SMA caching configured.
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


def make_credit_data(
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
        The first 49 observations are calculated so that the resulting
        50-day average equals the requested SMA50 when the final
        observation is the latest price.
    """
    closes = {}

    for symbol, current_price in latest.items():
        target_sma = sma50[symbol]

        # Solve for the first 49 observations:
        # (49 * prior_price + current_price) / 50 = target_sma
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


def test_credit_signal_healthy():
    """
    Verify Healthy classification when current ratio exceeds SMA50 ratio.

    Inputs:
        None.

    Output:
        None. Assertions verify the signal result.
    """
    signal = CreditSignal({"inputs": ["JNK", "SHY"]})

    result = signal.evaluate(
        make_credit_data(
            latest={"JNK": 105, "SHY": 100},
            sma50={"JNK": 100, "SHY": 100},
        ),
        context=make_evaluation_context(),
    )

    assert result["name"] == "credit"
    assert result["status"] == "Healthy"


def test_credit_signal_stressed():
    """
    Verify Stressed classification when current ratio is below SMA50.

    Inputs:
        None.

    Output:
        None. Assertions verify the signal result.
    """
    signal = CreditSignal({"inputs": ["JNK", "SHY"]})

    result = signal.evaluate(
        make_credit_data(
            latest={"JNK": 95, "SHY": 100},
            sma50={"JNK": 100, "SHY": 100},
        ),
        context=make_evaluation_context(),
    )

    assert result["status"] == "Stressed"


def test_credit_signal_requires_two_inputs():
    """
    Verify Unknown classification when configuration has one input.

    Inputs:
        None.

    Output:
        None. Assertions verify configuration validation.
    """
    signal = CreditSignal({"inputs": ["JNK"]})

    result = signal.evaluate(
        {"latest": {"JNK": 105}},
        context=make_evaluation_context(),
    )

    assert result["status"] == "Unknown"


def test_credit_signal_missing_input():
    """
    Verify Unknown classification when a configured proxy is missing.

    Inputs:
        None.

    Output:
        None. Assertions verify missing-data handling.
    """
    signal = CreditSignal({"inputs": ["JNK", "SHY"]})

    result = signal.evaluate(
        {
            "latest": {"JNK": 105},
            "closes": pd.DataFrame(
                {"JNK": [100] * 50}
            ),
        },
        context=make_evaluation_context(),
    )

    assert result["status"] == "Unknown"


def test_credit_signal_returns_explainable_evidence():
    """
    Verify that credit results contain complete calculation evidence.

    Inputs:
        None.

    Output:
        None. Assertions verify raw inputs and evidence structure.
    """
    signal = CreditSignal({"inputs": ["JNK", "SHY"]})

    result = signal.evaluate(
        make_credit_data(
            latest={"JNK": 105, "SHY": 100},
            sma50={"JNK": 100, "SHY": 100},
        ),
        context=make_evaluation_context(),
    )

    assert "evidence" in result

    evidence = result["evidence"]

    assert evidence["raw_inputs"]["latest"]["JNK"] == 105
    assert evidence["raw_inputs"]["latest"]["SHY"] == 100
    assert evidence["raw_inputs"]["dma50"]["JNK"] == 100
    assert evidence["raw_inputs"]["dma50"]["SHY"] == 100

    assert evidence["calculated_values"]["ratio_current"] == 1.05
    assert evidence["calculated_values"]["ratio_50"] == 1.0
    assert "rule" in evidence
    assert "why" in evidence

"""
Module: test_breadth.py

Purpose:
    Test BreadthSignal market breadth calculations, classification,
    constituent validation, and explanatory evidence.

Coverage:
    - Strong, Improving, and Weak breadth classifications.
    - SMA50 calculations using the shared EvaluationContext.
    - Constituent-level evidence.
    - Configured ETF proxies.
    - Regime configuration integration.
"""

from datetime import date

import pandas as pd
import pytest

from engine.regime.evaluation_context import EvaluationContext
from engine.regime.signals.breadth import BreadthSignal


def make_evaluation_context() -> EvaluationContext:
    """
    Create an independent evaluation context for BreadthSignal tests.

    Args:
        None.

    Returns:
        EvaluationContext: Context with SMA caching enabled and a
            fixed evaluation date for deterministic tests.
    """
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


def make_breadth_data(
    latest: dict,
    sma50: dict,
) -> dict:
    """
    Generate historical closing prices with the requested SMA50 values.

    Creates 50 observations per ETF. The first 49 observations are
    calculated so that the resulting 50-day average equals the
    requested SMA50 value.

    Args:
        latest (dict): Latest closing prices keyed by ETF symbol.
        sma50 (dict): Target SMA50 values keyed by ETF symbol.

    Returns:
        dict: Market data containing:
            - latest: Latest prices by symbol.
            - closes: Historical closing prices as a DataFrame.
    """
    closes = {}

    for proxy, current in latest.items():
        target_sma = sma50[proxy]

        # Solve for the previous 49 observations:
        # (49 * prior_price + current_price) / 50 = target_sma.
        prior_price = (50 * target_sma - current) / 49

        closes[proxy] = [prior_price] * 49 + [current]

    dates = pd.bdate_range(
        end="2026-12-18",
        periods=50,
    )

    return {
        "latest": latest,
        "closes": pd.DataFrame(closes, index=dates),
    }


def test_breadth_signal_strong():
    """Verify Strong classification when breadth exceeds the threshold."""
    signal = BreadthSignal(
        {
            "inputs": ["A", "B", "C", "D"],
            "thresholds": {
                "strong": 65,
                "neutral": 50,
                "weak": 35,
            },
        }
    )

    data = make_breadth_data(
        latest={
            "A": 110,
            "B": 110,
            "C": 110,
            "D": 90,
        },
        sma50={
            "A": 100,
            "B": 100,
            "C": 100,
            "D": 100,
        },
    )

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["status"] == "Strong"
    assert result["value"] == 75
    assert result["valid_total"] == 4
    assert result["passing"] == ["A", "B", "C"]
    assert result["failing"] == ["D"]


def test_breadth_signal_improving():
    """Verify Improving classification for intermediate breadth."""
    signal = BreadthSignal(
        {
            "inputs": ["A", "B", "C", "D"],
        }
    )

    data = make_breadth_data(
        latest={
            "A": 110,
            "B": 110,
            "C": 90,
            "D": 90,
        },
        sma50={
            "A": 100,
            "B": 100,
            "C": 100,
            "D": 100,
        },
    )

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["status"] == "Improving"
    assert result["value"] == 50


def test_breadth_signal_weak():
    """Verify Weak classification when breadth is below the weak threshold."""
    signal = BreadthSignal(
        {
            "inputs": ["A", "B", "C", "D"],
        }
    )

    data = make_breadth_data(
        latest={
            "A": 110,
            "B": 90,
            "C": 90,
            "D": 90,
        },
        sma50={
            "A": 100,
            "B": 100,
            "C": 100,
            "D": 100,
        },
    )

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert result["status"] == "Weak"
    assert result["value"] == 25


def test_breadth_signal_returns_explainable_evidence():
    """Verify aggregate and constituent-level explanatory evidence."""
    signal = BreadthSignal(
        {
            "inputs": ["XLC", "XLY", "XLP"],
        }
    )

    data = make_breadth_data(
        latest={
            "XLC": 105,
            "XLY": 110,
            "XLP": 95,
        },
        sma50={
            "XLC": 102,
            "XLY": 105,
            "XLP": 98,
        },
    )

    result = signal.evaluate(
        data,
        context=make_evaluation_context(),
    )

    assert "evidence" in result

    evidence = result["evidence"]

    # Verify evidence structure.
    assert "raw_inputs" in evidence
    assert "calculated_values" in evidence
    assert "etfs" in evidence
    assert "thresholds" in evidence
    assert "rule" in evidence
    assert "why" in evidence

    # Verify aggregate breadth calculation.
    assert evidence["calculated_values"]["pct_above_50"] == pytest.approx(
        66.6666667
    )
    assert evidence["calculated_values"]["passing_count"] == 2
    assert evidence["calculated_values"]["failing_count"] == 1
    assert evidence["calculated_values"]["valid_total"] == 3

    # Verify XLC passed.
    assert evidence["etfs"]["XLC"]["current"] == 105
    assert evidence["etfs"]["XLC"]["sma50"] == pytest.approx(102)
    assert evidence["etfs"]["XLC"]["status"] == "PASS"

    # Verify XLY passed.
    assert evidence["etfs"]["XLY"]["current"] == 110
    assert evidence["etfs"]["XLY"]["sma50"] == pytest.approx(105)
    assert evidence["etfs"]["XLY"]["status"] == "PASS"

    # Verify XLP failed.
    assert evidence["etfs"]["XLP"]["current"] == 95
    assert evidence["etfs"]["XLP"]["sma50"] == pytest.approx(98)
    assert evidence["etfs"]["XLP"]["status"] == "FAIL"


def test_breadth_signal_uses_configured_proxies():
    """Verify the signal uses the configured ETF constituents."""
    signal = BreadthSignal(
        {
            "inputs": ["XLC", "XLY", "XLP"],
        }
    )

    assert signal.proxies == ["XLC", "XLY", "XLP"]


def test_breadth_signal_loads_proxies_from_regime_config():
    """Verify breadth constituents are loaded from regime configuration."""
    from config.config_manager import get_config

    config = get_config("dev")

    breadth_config = config["regime"]["regime_system"]["signals"]["breadth"]

    assert breadth_config["inputs"] == [
        "XLC",
        "XLY",
        "XLP",
        "XLE",
        "XLF",
        "XLV",
        "XLI",
        "XLB",
        "XLRE",
        "XLK",
        "XLU",
    ]
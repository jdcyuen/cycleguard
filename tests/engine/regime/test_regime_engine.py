
from datetime import date

import pandas as pd
import pytest

from config.config_manager import get_config
from engine.regime.evaluation_context import EvaluationContext
from engine.regime.regime_engine import RegimeEngine

class DummySignal:
    def __init__(self, name, status):
        self._name = name
        self.status = status

    @property
    def name(self):
        return self._name

    def evaluate(self, data):
        return {
            "name": self.name,
            "status": self.status,
        }


def test_regime_engine_builds_signals_from_config():
    config = {
        "signals": {
            "trend": {
				"class_path": "engine.regime.signals.trend.TrendSignal",
				"enabled": True,
			},
        },
        "regimes": {},
        "fallback_regime": "TRANSITION",
    }

    engine = RegimeEngine(config)

    assert len(engine.aggregator.signals) == 1
    assert engine.aggregator.signals[0].name == "trend"


def test_regime_engine_evaluates_signals_and_classifies():
    production_config = get_config()["system"]["regime"]["regime_system"]

    config = {
        "signals": {
            "trend": production_config["signals"]["trend"],
        },
        "regimes": {
            "RISK_ON": {
                "conditions": {
                    "trend": "bullish",
                },
            },
        },
        "fallback_regime": "TRANSITION",
    }

    engine = RegimeEngine(config)

    context = EvaluationContext(
        as_of_date=date.today(),
        calculation_cache_config={},
    )

    dates = pd.bdate_range(
        end=date.today(),
        periods=250,
    )
    prices = [100 + (i * 0.1) for i in range(250)]

    result = engine.evaluate(
        {
            "closes": pd.DataFrame(
                {"^GSPC": prices},
                index=dates,
            ),
            "ohlc": pd.DataFrame(),
        },
        context=context,
    )

    assert result["signals"]["trend"]["status"] == "bullish"
    assert result["regime"] == "RISK_ON"

def test_regime_engine_works_with_regime_yaml():
    """
    Verify RegimeEngine loads all registered signals using the complete
    application configuration, including dedicated signal YAML files.
    """

    config = get_config("dev")
    regime_config = config["regime"]["regime_system"]

    engine = RegimeEngine(regime_config)

    assert len(engine.aggregator.signals) == 6
    assert engine.classifier.fallback_regime == "TRANSITION"

def test_regime_engine_evaluates_all_configured_signals():
    """
    Verify all configured regime signals can be evaluated using the
    merged application configuration.
    """

    config = get_config("dev")
    regime_config = config["regime"]["regime_system"]

    engine = RegimeEngine(regime_config)

    dates = pd.bdate_range(
        end=date.today(),
        periods=250,
    )
    prices = [100 + (i * 0.1) for i in range(250)]

    context = EvaluationContext(
        as_of_date=date.today(),
        calculation_cache_config=config["system"]["calculation_cache"],
    )

    result = engine.evaluate(
        {
            "closes": pd.DataFrame(
                {"^GSPC": prices},
                index=dates,
            ),
            "ohlc": pd.DataFrame(),
            "current": 105,
            "dma50": {
                "^GSPC": 100,
                "QQQ": 100,
                "SMH": 100,
                "JNK": 100,
                "SHY": 100,
            },
            "dma200": {
                "^GSPC": 100,
            },
            "value": 15,
            "latest": {
                "CAPE": 25,
                "^GSPC": 105,
                "^VIX": 15,
                "QQQ": 105,
                "SMH": 105,
                "JNK": 105,
                "SHY": 100,
            },
        },
        context=context,
    )

    assert len(result["signals"]) == 6
    assert "trend" in result["signals"]
    assert "breadth" in result["signals"]
    assert "volatility" in result["signals"]
    assert "leadership" in result["signals"]
    assert "credit" in result["signals"]
    assert "cape" in result["signals"]
    assert "regime" in result

def test_regime_engine_preserves_signal_evidence():
    production_config = get_config()["system"]["regime"]["regime_system"]

    config = {
        "signals": {
            "trend": production_config["signals"]["trend"],
        },
        "regimes": {},
        "fallback_regime": "TRANSITION",
    }

    engine = RegimeEngine(config)

    dates = pd.bdate_range(
        end=date.today(),
        periods=250,
    )

    context = EvaluationContext(
        as_of_date=date.today(),
        calculation_cache_config={},
    )

    result = engine.evaluate(
        {
            "closes": pd.DataFrame(
                {"^GSPC": ([100.0] * 249) + [105.0]},
                index=dates,
            ),
            "ohlc": pd.DataFrame(),
            "current": 105,
            "dma50": 100,
            "dma200": 100,
        },
        context=context,
    )

    trend = result["signals"]["trend"]

    assert "evidence" in trend
    assert trend["evidence"]["raw_inputs"]["current"] == 105
    assert trend["evidence"]["calculated_values"]["dma50"] == pytest.approx(100.1)
    assert trend["evidence"]["calculated_values"]["dma200"] == pytest.approx(100.025)
    assert "rule" in trend["evidence"]
    assert "why" in trend["evidence"]
	

def test_regime_engine_skips_disabled_signals():
    """Disabled signals must not be instantiated or evaluated."""

    config = {
        "signals": {
            "trend": {
                "class_path": "engine.regime.signals.trend.TrendSignal",
                "enabled": True,
            },
            "breadth": {
                "class_path": "engine.regime.signals.breadth.BreadthSignal",
                "enabled": False,
            },
        },
        "regimes": {},
        "fallback_regime": "TRANSITION",
    }

    engine = RegimeEngine(config)

    signal_names = [
        signal.name
        for signal in engine.aggregator.signals
    ]

    assert signal_names == ["trend"]


def test_regime_engine_defaults_missing_enabled_to_true():
    """Signals without an enabled property must remain enabled."""

    config = {
        "signals": {
            "trend": {
                "class_path": "engine.regime.signals.trend.TrendSignal",
            },
        },
        "regimes": {},
        "fallback_regime": "TRANSITION",
    }

    engine = RegimeEngine(config)

    assert len(engine.aggregator.signals) == 1
    assert engine.aggregator.signals[0].name == "trend"


def test_regime_engine_rejects_all_signals_disabled():
    """Engine initialization must fail when no signals are enabled."""

    config = {
        "signals": {
            "trend": {
                "class_path": "engine.regime.signals.trend.TrendSignal",
                "enabled": False,
            },
            "breadth": {
                "class_path": "engine.regime.signals.breadth.BreadthSignal",
                "enabled": False,
            },
        },
        "regimes": {},
        "fallback_regime": "TRANSITION",
    }

    with pytest.raises(
        ValueError,
        match="at least one enabled market signal",
    ):
        RegimeEngine(config)


def test_regime_engine_rejects_invalid_enabled_type():
    """The enabled property must contain a YAML boolean."""

    config = {
        "signals": {
            "trend": {
                "class_path": "engine.regime.signals.trend.TrendSignal",
                "enabled": "yes",
            },
        },
        "regimes": {},
        "fallback_regime": "TRANSITION",
    }

    with pytest.raises(
        TypeError,
        match="must be a boolean",
    ):
        RegimeEngine(config)


def test_regime_engine_rejects_regime_reference_to_disabled_signal():
    """Regime conditions cannot depend on disabled signals."""

    config = {
        "signals": {
            "trend": {
                "class_path": "engine.regime.signals.trend.TrendSignal",
                "enabled": True,
            },
            "breadth": {
                "class_path": "engine.regime.signals.breadth.BreadthSignal",
                "enabled": False,
            },
        },
        "regimes": {
            "RISK_ON": {
                "conditions": {
                    "trend": "bullish",
                    "breadth": "strong",
                },
            },
        },
        "fallback_regime": "TRANSITION",
    }

    with pytest.raises(
        ValueError,
        match="not configured and enabled",
    ):
        RegimeEngine(config)


def test_regime_engine_rejects_undefined_regime_signal():
    """Regime conditions cannot reference undefined signals."""

    config = {
        "signals": {
            "trend": {
                "class_path": "engine.regime.signals.trend.TrendSignal",
                "enabled": True,
            },
        },
        "regimes": {
            "RISK_ON": {
                "conditions": {
                    "trend": "bullish",
                    "breadth": "strong",
                },
            },
        },
        "fallback_regime": "TRANSITION",
    }

    with pytest.raises(
        ValueError,
        match="not configured and enabled",
    ):
        RegimeEngine(config)

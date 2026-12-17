
import logging
from types import SimpleNamespace

import pytest

from engine.regime.signal_factory import SignalFactory
from engine.regime.signals.base import MarketSignal
from engine.regime.signals.trend import TrendSignal
from engine.regime.signals.breadth import BreadthSignal
from engine.regime.signals.volatility import VolatilitySignal
from engine.regime.signals.leadership import LeadershipSignal
from engine.regime.signals.credit import CreditSignal
from engine.regime.signals.cape import CapeSignal


@pytest.mark.parametrize(
    ("class_path", "expected_class"),
    [
        (
            "engine.regime.signals.trend.TrendSignal",
            TrendSignal,
        ),
        (
            "engine.regime.signals.breadth.BreadthSignal",
            BreadthSignal,
        ),
        (
            "engine.regime.signals.volatility.VolatilitySignal",
            VolatilitySignal,
        ),
        (
            "engine.regime.signals.leadership.LeadershipSignal",
            LeadershipSignal,
        ),
        (
            "engine.regime.signals.credit.CreditSignal",
            CreditSignal,
        ),
        (
            "engine.regime.signals.cape.CapeSignal",
            CapeSignal,
        ),
    ],
)
def test_create_configured_signal(class_path, expected_class):
    config = {
        "class_path": class_path,
        "enabled": True,
    }

    signal = SignalFactory.create("test_signal", config)

    assert isinstance(signal, expected_class)


def test_create_signal_preserves_configuration():
    config = {
        "class_path": "engine.regime.signals.trend.TrendSignal",
        "inputs": ["QQQ"],
        "method": "price_vs_sma",
    }

    signal = SignalFactory.create("trend", config)

    assert isinstance(signal, TrendSignal)
    assert signal.config == config
    assert signal.proxy == "QQQ"


def test_create_signal_logs_success(caplog):
    config = {
        "class_path": "engine.regime.signals.trend.TrendSignal",
    }

    with caplog.at_level(logging.INFO):
        SignalFactory.create("trend", config)

    assert "Successfully created market signal 'trend'" in caplog.text


def test_missing_class_path_raises_error(caplog):
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="missing its class_path"):
            SignalFactory.create("trend", {})

    assert "missing a valid class_path" in caplog.text


def test_invalid_class_path_raises_error():
    config = {
        "class_path": "invalid",
    }

    with pytest.raises(ValueError, match="Invalid class_path"):
        SignalFactory.create("trend", config)


def test_unloadable_class_path_raises_error(caplog):
    config = {
        "class_path": "engine.regime.signals.invalid.MissingSignal",
    }

    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="Unable to load signal"):
            SignalFactory.create("invalid", config)

    assert "Unable to load implementation" in caplog.text


def test_non_market_signal_class_raises_error():
    config = {
        "class_path": "builtins.str",
    }

    with pytest.raises(TypeError, match="must inherit from MarketSignal"):
        SignalFactory.create("invalid", config)


def test_invalid_configuration_type_raises_error():
    with pytest.raises(TypeError, match="must be a dictionary"):
        SignalFactory.create("trend", None)


def test_constructor_failure_is_logged_and_propagated(monkeypatch, caplog):

    class BrokenSignal(MarketSignal):

        def __init__(self, config):
            raise RuntimeError("Signal initialization failed")

        @property
        def name(self) -> str:
            return "broken"

        def evaluate(self, data) -> dict:
            return {}

    def mock_import_module(module_path):
        return SimpleNamespace(BrokenSignal=BrokenSignal)

    monkeypatch.setattr(
        "engine.regime.signal_factory.import_module",
        mock_import_module,
    )

    config = {
        "class_path": "test_module.BrokenSignal",
    }

    with caplog.at_level(logging.ERROR):
        with pytest.raises(
            RuntimeError,
            match="Signal initialization failed",
        ):
            SignalFactory.create("broken", config)

    assert "Failed to instantiate market signal 'broken'" in caplog.text

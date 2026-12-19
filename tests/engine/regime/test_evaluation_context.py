from datetime import date

import pytest

from engine.regime.evaluation_context import EvaluationContext


@pytest.fixture
def cache_config() -> dict:
    return {
        "enabled": True,
        "default_ttl_seconds": 1800,
        "calculations": {
            "sma": {"ttl_seconds": 1800},
            "adx": {"ttl_seconds": 900},
        },
    }


def test_context_creates_unique_evaluation_ids(cache_config: dict) -> None:
    first = EvaluationContext(date(2026, 12, 18), cache_config)
    second = EvaluationContext(date(2026, 12, 18), cache_config)

    assert first.evaluation_id != second.evaluation_id


def test_context_has_independent_caches(cache_config: dict) -> None:
    first = EvaluationContext(date(2026, 12, 18), cache_config)
    second = EvaluationContext(date(2026, 12, 18), cache_config)

    first.cache["test"] = (100.0, 999999.0)

    assert "test" not in second.cache


def test_context_provides_shared_calculation_service(
    cache_config: dict,
) -> None:
    context = EvaluationContext(date(2026, 12, 18), cache_config)

    assert context.calculation_service is not None


def test_calculation_specific_ttl_overrides_default(
    cache_config: dict,
) -> None:
    context = EvaluationContext(date(2026, 12, 18), cache_config)

    assert context.get_ttl_seconds("sma") == 1800
    assert context.get_ttl_seconds("adx") == 900


def test_unknown_calculation_uses_default_ttl(
    cache_config: dict,
) -> None:
    context = EvaluationContext(date(2026, 12, 18), cache_config)

    assert context.get_ttl_seconds("unknown") == 1800


def test_disabled_cache_returns_zero_ttl(
    cache_config: dict,
) -> None:
    cache_config["enabled"] = False
    context = EvaluationContext(date(2026, 12, 18), cache_config)

    assert context.get_ttl_seconds("sma") == 0


def test_invalid_evaluation_date_raises_error(
    cache_config: dict,
) -> None:
    with pytest.raises(TypeError):
        EvaluationContext("2026-12-18", cache_config)


def test_invalid_ttl_raises_error(cache_config: dict) -> None:
    cache_config["calculations"]["sma"]["ttl_seconds"] = -1
    context = EvaluationContext(date(2026, 12, 18), cache_config)

    with pytest.raises(ValueError):
        context.get_ttl_seconds("sma")

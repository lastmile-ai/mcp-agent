import pytest
from mcp.types import ModelPreferences

from mcp_agent.core.context import Context
from mcp_agent.workflows.llm.llm_selector import ModelInfo, ModelSelector


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("ratio", [0, 0.1, 1.0, 3.0, 10.0])
def test_cost_selection_uses_the_requested_token_ratio(reverse, ratio):
    def model(name, output_cost):
        return ModelInfo(
            name=name,
            provider="test",
            metrics={
                "cost": {"input_cost_per_1m": 1, "output_cost_per_1m": output_cost},
                "speed": {"time_to_first_token_ms": 100, "tokens_per_second": 10},
                "intelligence": {"quality_score": 1},
            },
        )

    expensive = model("expensive", 12)
    cheap = model("cheap", 10)
    models = [expensive, cheap]
    if reverse:
        models.reverse()
    selector = ModelSelector(models=models, context=Context())
    preferences = ModelPreferences(costPriority=1, ioRatio=ratio)
    assert selector.select_best_model(preferences) is cheap
    assert selector.select_best_model(ModelPreferences(costPriority=1)) is cheap


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(
    ("ratio", "expected_name"),
    [
        (0, "input_heavy"),
        (0.1, "input_heavy"),
        (3.0, "output_heavy"),
        (10.0, "output_heavy"),
        (None, "output_heavy"),
    ],
)
def test_cost_selection_swaps_winner_across_token_ratios(reverse, ratio, expected_name):
    def model(name, input_cost, output_cost):
        return ModelInfo(
            name=name,
            provider="test",
            metrics={
                "cost": {
                    "input_cost_per_1m": input_cost,
                    "output_cost_per_1m": output_cost,
                },
                "speed": {"time_to_first_token_ms": 100, "tokens_per_second": 10},
                "intelligence": {"quality_score": 1},
            },
        )

    input_heavy = model("input_heavy", 10, 1)
    output_heavy = model("output_heavy", 1, 5)
    models = [input_heavy, output_heavy]
    if reverse:
        models.reverse()
    selector = ModelSelector(models=models, context=Context())
    prefs = (
        ModelPreferences(costPriority=1)
        if ratio is None
        else ModelPreferences(costPriority=1, ioRatio=ratio)
    )
    assert selector.select_best_model(prefs).name == expected_name


@pytest.mark.parametrize("ratio", [0, 0.1, 10, None])
def test_explicit_blended_cost_keeps_precedence_over_token_prices(ratio):
    def model(name, blend, output):
        return ModelInfo(
            name=name,
            provider="test",
            metrics={
                "cost": {
                    "blended_cost_per_1m": blend,
                    "input_cost_per_1m": 1,
                    "output_cost_per_1m": output,
                },
                "speed": {"time_to_first_token_ms": 100, "tokens_per_second": 10},
                "intelligence": {"quality_score": 1},
            },
        )

    expensive = model("expensive", 10, 1)
    cheap = model("cheap", 2, 100)
    selector = ModelSelector(models=[expensive, cheap], context=Context())
    assert (
        selector.select_best_model(ModelPreferences(costPriority=1, ioRatio=ratio))
        is cheap
    )

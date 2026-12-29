import pytest
from mcp.types import ModelPreferences

from mcp_agent.core.context import Context
from mcp_agent.workflows.llm.llm_selector import ModelInfo, ModelSelector


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("ratio", [0.1, 1.0, 3.0, 10.0])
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


def test_explicit_blended_cost_keeps_precedence_over_token_prices():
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
        selector.select_best_model(ModelPreferences(costPriority=1, ioRatio=0.1))
        is cheap
    )

import pytest
from mcp.types import ModelPreferences

from mcp_agent.core.context import Context
from mcp_agent.workflows.llm.llm_selector import ModelInfo, ModelSelector


def model(name, cost, benchmarks):
    return ModelInfo(
        name=name,
        provider="test",
        metrics={
            "cost": {"blended_cost_per_1m": cost},
            "speed": {"time_to_first_token_ms": 100, "tokens_per_second": 10},
            "intelligence": benchmarks,
        },
    )


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("priority", ["costPriority", "intelligencePriority"])
@pytest.mark.parametrize("ignored_benchmark", ["mmlu_score", "custom_score"])
def test_missing_weighted_benchmark_does_not_prevent_selection(
    reverse, priority, ignored_benchmark
):
    partial = model("partial", 1, {ignored_benchmark: 0.9})
    measured = model("measured", 3, {ignored_benchmark: 0.5, "gsm8k_score": 0.8})
    models = [partial, measured]
    if reverse:
        models.reverse()
    selector = ModelSelector(
        models=models,
        benchmark_weights={ignored_benchmark: 0.0, "gsm8k_score": 1.0},
        context=Context(),
    )

    result = selector.select_best_model(ModelPreferences(**{priority: 1}))

    assert result is (partial if priority == "costPriority" else measured)


def test_available_positive_weight_is_renormalized():
    lower = model("lower", 1, {"mmlu_score": 0.5})
    higher = model("higher", 1, {"mmlu_score": 0.9})
    selector = ModelSelector(
        models=[lower, higher],
        benchmark_weights={"mmlu_score": 0.25, "gsm8k_score": 0.75},
        context=Context(),
    )
    assert (
        selector.select_best_model(ModelPreferences(intelligencePriority=1)) is higher
    )


def test_unweighted_benchmark_keeps_existing_average_fallback():
    lower = model("lower", 1, {"mmlu_score": 0.5, "quality_score": 0.2})
    higher = model("higher", 1, {"mmlu_score": 0.9, "quality_score": 0.8})
    selector = ModelSelector(
        models=[lower, higher],
        benchmark_weights={"mmlu_score": 0.0, "gsm8k_score": 1.0},
        context=Context(),
    )
    assert (
        selector.select_best_model(ModelPreferences(intelligencePriority=1)) is higher
    )

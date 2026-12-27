import pytest
from mcp.types import ModelPreferences

from mcp_agent.core.context import Context
from mcp_agent.workflows.llm.llm_selector import ModelInfo, ModelSelector


def model(name, benchmarks):
    return ModelInfo(
        name=name,
        provider="test",
        metrics={
            "cost": {"blended_cost_per_1m": 1},
            "speed": {"time_to_first_token_ms": 100, "tokens_per_second": 10},
            "intelligence": benchmarks,
        },
    )


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("explicit_weights", [False, True])
def test_builtin_benchmarks_use_declared_weights(reverse, explicit_weights):
    balanced = model(
        "balanced", {"mmlu_score": 70, "gsm8k_score": 100, "bbh_score": 100}
    )
    stronger_mmlu = model(
        "stronger_mmlu", {"mmlu_score": 100, "gsm8k_score": 82, "bbh_score": 82}
    )
    models = [balanced, stronger_mmlu]
    if reverse:
        models.reverse()
    weights = {"mmlu_score": 0.4, "gsm8k_score": 0.3, "bbh_score": 0.3}
    selector = ModelSelector(
        models=models,
        benchmark_weights=weights if explicit_weights else None,
        context=Context(),
    )

    selected = selector.select_best_model(ModelPreferences(intelligencePriority=1))

    # Weighted scores are 0.880 and 0.892; equal averaging reverses the ranking.
    assert selected is stronger_mmlu
    assert selector._calculate_intelligence_score(
        stronger_mmlu, selector.max_values
    ) == pytest.approx(0.892)


def test_quality_only_catalog_keeps_existing_ranking():
    lower = model("lower", {"quality_score": 0.2})
    higher = model("higher", {"quality_score": 0.8})
    selector = ModelSelector(models=[lower, higher], context=Context())
    assert (
        selector.select_best_model(ModelPreferences(intelligencePriority=1)) is higher
    )

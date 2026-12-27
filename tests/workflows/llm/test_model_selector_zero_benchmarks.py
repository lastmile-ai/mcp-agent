from types import SimpleNamespace

import pytest
from mcp.types import ModelPreferences
from opentelemetry.trace import NoOpTracer

from mcp_agent.workflows.llm import llm_selector


def model(name, cost, benchmarks):
    return llm_selector.ModelInfo(
        name=name,
        provider="test",
        metrics={
            "cost": {"blended_cost_per_1m": cost},
            "speed": {"time_to_first_token_ms": 100, "tokens_per_second": 10},
            "intelligence": benchmarks,
        },
    )


@pytest.fixture
def make_selector(monkeypatch):
    monkeypatch.setattr(llm_selector, "get_tracer", lambda _: NoOpTracer())

    def create(models):
        return llm_selector.ModelSelector(
            models=models, context=SimpleNamespace(tracing_enabled=False)
        )

    return create


@pytest.mark.parametrize(
    "benchmark",
    ["quality_score", "mmlu_score", "gsm8k_score", "bbh_score", "task_accuracy"],
)
def test_zero_benchmark_does_not_prevent_cost_selection(make_selector, benchmark):
    expensive = model("expensive", 3, {benchmark: 0})
    cheap = model("cheap", 1, {benchmark: 0})
    selector = make_selector([expensive, cheap])
    assert selector.select_best_model(ModelPreferences(costPriority=1)) is cheap


def test_zero_benchmark_keeps_other_intelligence_metrics(make_selector):
    lower = model("lower", 1, {"quality_score": 0.2, "mmlu_score": 0})
    higher = model("higher", 1, {"quality_score": 0.8, "mmlu_score": 0})
    selector = make_selector([lower, higher])
    assert (
        selector.select_best_model(ModelPreferences(intelligencePriority=1)) is higher
    )


@pytest.mark.parametrize("benchmarks", [{}, {"quality_score": 0.5}])
def test_missing_and_positive_benchmarks_keep_cost_ranking(make_selector, benchmarks):
    expensive = model("expensive", 3, benchmarks)
    cheap = model("cheap", 1, benchmarks)
    selector = make_selector([expensive, cheap])
    assert selector.select_best_model(ModelPreferences(costPriority=1)) is cheap

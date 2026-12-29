from unittest.mock import AsyncMock, MagicMock

import pytest

from mcp_agent.agents.agent import Agent
from mcp_agent.core.context import Context
from mcp_agent.workflows.evaluator_optimizer.evaluator_optimizer import (
    EvaluationResult,
    EvaluatorOptimizerLLM,
    QualityRating,
)
from mcp_agent.workflows.llm.augmented_llm import AugmentedLLM


class ConcreteWorkflow(EvaluatorOptimizerLLM):
    async def generate_stream(self, message, request_params=None):
        raise NotImplementedError
        yield


def workflow(drafts, ratings, budget):
    optimizer = MagicMock(spec=AugmentedLLM)
    optimizer.name = "optimizer"
    optimizer.instruction = "Write a response"
    optimizer.agent = Agent(name="optimizer")
    optimizer.history = []
    optimizer.generate = AsyncMock(side_effect=[[draft] for draft in drafts])
    evaluator = MagicMock(spec=AugmentedLLM)
    evaluator.instruction = "Evaluate the response"
    evaluator.generate_structured = AsyncMock(
        side_effect=[
            EvaluationResult(
                rating=rating,
                feedback="Review this draft",
                needs_improvement=rating != QualityRating.EXCELLENT,
            )
            for rating in ratings
        ]
    )
    result = ConcreteWorkflow(
        optimizer=optimizer,
        evaluator=evaluator,
        min_rating=QualityRating.EXCELLENT,
        max_refinements=budget,
        context=Context(),
    )
    return result, optimizer, evaluator


@pytest.mark.asyncio
@pytest.mark.parametrize("budget", [1, 2, 3])
async def test_final_refinement_can_be_selected(budget):
    drafts = [f"draft {index}" for index in range(budget + 1)]
    run, optimizer, evaluator = workflow(
        drafts, [QualityRating.POOR] * budget + [QualityRating.EXCELLENT], budget
    )

    assert await run.generate("Write an answer") == [drafts[-1]]
    assert optimizer.generate.await_count == budget + 1
    assert evaluator.generate_structured.await_count == budget + 1
    assert drafts[-1] in evaluator.generate_structured.await_args.kwargs["message"]


@pytest.mark.asyncio
async def test_worse_final_refinement_does_not_replace_the_better_draft():
    run, optimizer, evaluator = workflow(
        ["better", "worse"], [QualityRating.GOOD, QualityRating.POOR], 1
    )
    assert await run.generate("Write an answer") == ["better"]
    assert optimizer.generate.await_count == 2
    assert evaluator.generate_structured.await_count == 2


@pytest.mark.asyncio
async def test_zero_refinements_keeps_initial_generation_without_evaluation():
    run, optimizer, evaluator = workflow(["initial"], [], 0)
    assert await run.generate("Write an answer") == ["initial"]
    assert optimizer.generate.await_count == 1
    evaluator.generate_structured.assert_not_awaited()


@pytest.mark.asyncio
async def test_acceptable_initial_generation_does_not_refine():
    run, optimizer, evaluator = workflow(["initial"], [QualityRating.EXCELLENT], 3)
    assert await run.generate("Write an answer") == ["initial"]
    assert optimizer.generate.await_count == 1
    assert evaluator.generate_structured.await_count == 1

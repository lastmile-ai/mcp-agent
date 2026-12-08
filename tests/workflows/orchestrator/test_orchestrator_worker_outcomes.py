import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from mcp_agent.agents.agent import Agent
from mcp_agent.executor.executor import AsyncioExecutor
from mcp_agent.workflows.llm.augmented_llm import RequestParams
from mcp_agent.workflows.orchestrator.orchestrator import Orchestrator
from mcp_agent.workflows.orchestrator.orchestrator_models import (
    AgentTask,
    NextStep,
    Plan,
    Step,
    TaskWithResult,
    format_plan_result,
    format_task_result,
    worker_outcome_from_result,
)

from .conftest import MockAugmentedLLM


class ConcreteOrchestrator(Orchestrator):
    """Orchestrator on main is abstract because generate_stream is abstract on AugmentedLLM."""

    async def generate_stream(self, message, request_params=None):
        raise NotImplementedError("Streaming is not used in these tests")


class ConcreteMockLLM(MockAugmentedLLM):
    async def generate_stream(self, message, request_params=None):
        raise NotImplementedError


SUCCESS_TEXT = "artifact missing"
SIBLING_TEXT = "sibling-ok"


class ScriptedWorker(ConcreteMockLLM):
    """Worker LLM whose generate_str runs the provided behavior."""

    def __init__(self, name, behavior, context):
        super().__init__(
            agent=Agent(name=name, instruction=f"{name} instruction"),
            context=context,
            name=name,
        )
        self._behavior = behavior

    async def generate_str(self, message, request_params=None):
        result = self._behavior()
        if asyncio.iscoroutine(result):
            result = await result
        return result

    async def generate_stream(self, message, request_params=None):
        raise NotImplementedError


def _success():
    return SUCCESS_TEXT


def _error():
    raise RuntimeError(SUCCESS_TEXT)


def _empty_success():
    return ""


def _cancel():
    raise asyncio.CancelledError()


def _sibling():
    return SIBLING_TEXT


def _work_step():
    return Step(
        description="Collect artifacts",
        tasks=[
            AgentTask(description="Fetch artifact", agent="worker_one"),
            AgentTask(description="Confirm sibling", agent="worker_two"),
        ],
    )


@pytest.fixture
def real_executor_context(mock_context):
    mock_context.tracer = None
    mock_context.tracing_enabled = False
    mock_context.executor = AsyncioExecutor()
    return mock_context


def _build_orchestrator(context, plan_type, planner_side_effect, first_behavior):
    worker_one = ScriptedWorker("worker_one", first_behavior, context)
    worker_two = ScriptedWorker("worker_two", _sibling, context)
    orchestrator = ConcreteOrchestrator(
        llm_factory=lambda agent: ConcreteMockLLM(agent=agent, context=context),
        available_agents=[worker_one, worker_two],
        context=context,
        plan_type=plan_type,
    )
    orchestrator.executor = context.executor

    planner_messages = []
    synthesizer_messages = []

    async def plan(*args, **kwargs):
        message = kwargs.get("message", args[0] if args else None)
        planner_messages.append(message)
        result = planner_side_effect[len(planner_messages) - 1]
        if callable(result):
            result = result()
        return result

    async def synthesize(*args, **kwargs):
        message = kwargs.get("message", args[0] if args else None)
        synthesizer_messages.append(message)
        return "synthesized"

    orchestrator.planner = MagicMock()
    orchestrator.planner.generate_structured = AsyncMock(side_effect=plan)
    orchestrator.synthesizer = MagicMock()
    orchestrator.synthesizer.generate_str = AsyncMock(side_effect=synthesize)
    return orchestrator, planner_messages, synthesizer_messages


def _full_planner_scripts():
    step = _work_step()
    return [
        Plan(steps=[step], is_complete=False),
        Plan(steps=[], is_complete=True),
    ]


def _iterative_planner_scripts():
    step = _work_step()
    return [
        NextStep(
            description=step.description,
            tasks=step.tasks,
            is_complete=False,
        ),
        NextStep(description="Done", tasks=[], is_complete=True),
    ]


def _task_records(plan_result):
    return [
        task.model_dump()
        for step in plan_result.step_results
        for task in step.task_results
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("plan_type", ["full", "iterative"])
async def test_worker_failure_and_cancellation_are_distinct_from_success(
    real_executor_context, plan_type
):
    """A worker exception must not serialize the same way as a successful return with the same text."""
    params = RequestParams(use_history=False, max_iterations=5, maxTokens=1024)

    async def run(first_behavior):
        scripts = (
            _full_planner_scripts()
            if plan_type == "full"
            else _iterative_planner_scripts()
        )
        orchestrator, planner_messages, synthesizer_messages = _build_orchestrator(
            real_executor_context, plan_type, scripts, first_behavior
        )
        plan_result = await orchestrator.execute(
            objective="Recover the artifact", request_params=params
        )
        return plan_result, planner_messages, synthesizer_messages

    success, success_plans, success_synth = await run(_success)
    error, error_plans, error_synth = await run(_error)
    empty, empty_plans, empty_synth = await run(_empty_success)
    cancelled, cancelled_plans, cancelled_synth = await run(_cancel)

    # Sibling success is always present.
    for plan_result in (success, error, empty, cancelled):
        assert plan_result.step_results[0].task_results[1].result == SIBLING_TEXT
        assert plan_result.step_results[0].task_results[1].outcome == "success"

    success_records = _task_records(success)
    error_records = _task_records(error)
    empty_records = _task_records(empty)
    cancelled_records = _task_records(cancelled)

    assert success_records != error_records
    assert empty_records != cancelled_records

    assert success.step_results[0].task_results[0].outcome == "success"
    assert success.step_results[0].task_results[0].result == SUCCESS_TEXT
    assert error.step_results[0].task_results[0].outcome == "error"
    assert error.step_results[0].task_results[0].result == SUCCESS_TEXT
    assert empty.step_results[0].task_results[0].outcome == "success"
    assert empty.step_results[0].task_results[0].result == ""
    assert cancelled.step_results[0].task_results[0].outcome == "cancelled"

    # Second planner prompt and synthesis prompt also differ for those pairs.
    assert len(success_plans) == 2
    assert len(error_plans) == 2
    assert success_plans[1] != error_plans[1]
    assert empty_plans[1] != cancelled_plans[1]
    assert success_synth != error_synth
    assert empty_synth != cancelled_synth
    assert "Outcome: error" in error_plans[1]
    assert "Outcome: cancelled" in cancelled_plans[1]
    assert "Outcome: success" in success_plans[1]
    assert "Outcome: error" in error_synth[0]
    assert "Outcome: cancelled" in cancelled_synth[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("plan_type", ["full", "iterative"])
async def test_cancelling_execute_while_a_worker_waits_does_not_replan(
    real_executor_context, plan_type
):
    """Cancelling the outer execute() must propagate and not call the planner or synthesizer again."""
    started = asyncio.Event()

    def hang():
        async def _hang():
            started.set()
            await asyncio.Event().wait()

        return _hang()

    scripts = (
        _full_planner_scripts() if plan_type == "full" else _iterative_planner_scripts()
    )
    orchestrator, planner_messages, synthesizer_messages = _build_orchestrator(
        real_executor_context, plan_type, scripts, hang
    )
    params = RequestParams(use_history=False, max_iterations=5, maxTokens=1024)
    task = asyncio.create_task(
        orchestrator.execute(objective="Recover the artifact", request_params=params)
    )
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert len(planner_messages) == 1
    assert synthesizer_messages == []


@pytest.mark.asyncio
@pytest.mark.skipif(
    not hasattr(asyncio.Task, "cancelling"),
    reason="Task.cancelling() is only available on Python 3.11+",
)
@pytest.mark.parametrize("plan_type", ["full", "iterative"])
async def test_preexisting_cancellation_count_does_not_discard_successful_workers(
    real_executor_context, plan_type
):
    """A leftover cancelling() count must not discard successful worker results."""
    if not hasattr(asyncio.Task, "cancelling"):
        pytest.skip("Task.cancelling() is only available on Python 3.11+")

    current = asyncio.current_task()
    assert current is not None
    current.cancel()
    try:
        await asyncio.sleep(0)
    except asyncio.CancelledError:
        pass

    try:
        assert current.cancelling() > 0
        scripts = (
            _full_planner_scripts()
            if plan_type == "full"
            else _iterative_planner_scripts()
        )
        orchestrator, planner_messages, synthesizer_messages = _build_orchestrator(
            real_executor_context, plan_type, scripts, _success
        )
        params = RequestParams(use_history=False, max_iterations=5, maxTokens=1024)
        plan_result = await orchestrator.execute(
            objective="Recover the artifact", request_params=params
        )
        assert plan_result.step_results[0].task_results[0].outcome == "success"
        assert plan_result.step_results[0].task_results[0].result == SUCCESS_TEXT
        assert plan_result.step_results[0].task_results[1].outcome == "success"
        assert plan_result.step_results[0].task_results[1].result == SIBLING_TEXT
        assert len(planner_messages) == 2
        assert len(synthesizer_messages) == 1
        assert "Outcome: success" in planner_messages[1]
        assert "Outcome: success" in synthesizer_messages[0]
    finally:
        while current.cancelling() > 0:
            current.uncancel()


def test_worker_outcome_from_result_distinguishes_exception_text():
    assert worker_outcome_from_result("artifact missing") == (
        "success",
        "artifact missing",
    )
    assert worker_outcome_from_result(RuntimeError("artifact missing")) == (
        "error",
        "artifact missing",
    )
    assert worker_outcome_from_result("") == ("success", "")
    assert worker_outcome_from_result(asyncio.CancelledError()) == (
        "cancelled",
        "CancelledError",
    )


def test_format_task_result_includes_outcome():
    formatted = format_task_result(
        TaskWithResult(
            description="Fetch artifact",
            result="artifact missing",
            outcome="error",
        )
    )
    assert "Fetch artifact" in formatted
    assert "artifact missing" in formatted
    assert "Outcome: error" in formatted


def test_format_plan_result_includes_task_outcome():
    from mcp_agent.workflows.orchestrator.orchestrator_models import (
        PlanResult,
        StepResult,
    )

    step = _work_step()
    plan_result = PlanResult(
        objective="Recover the artifact",
        plan=Plan(steps=[step], is_complete=False),
        step_results=[
            StepResult(
                step=step,
                task_results=[
                    TaskWithResult(
                        description="Fetch artifact",
                        result="artifact missing",
                        outcome="error",
                    ),
                    TaskWithResult(
                        description="Confirm sibling",
                        result=SIBLING_TEXT,
                        outcome="success",
                    ),
                ],
                result="step",
            )
        ],
        is_complete=False,
    )
    formatted = format_plan_result(plan_result)
    assert "Outcome: error" in formatted
    assert "Outcome: success" in formatted


def test_missing_outcome_on_old_task_record_is_unknown():
    """Records written before outcome existed must not be read back as success."""
    old_failure = TaskWithResult.model_validate(
        {"description": "Fetch artifact", "result": "artifact missing"}
    )
    old_cancelled = TaskWithResult.model_validate(
        {"description": "Fetch artifact", "result": "CancelledError"}
    )

    assert "outcome" not in old_failure.model_fields_set
    assert old_failure.outcome == "unknown"
    assert old_cancelled.outcome == "unknown"
    assert "Outcome: unknown" in format_task_result(old_failure)
    assert "Outcome: success" not in format_task_result(old_failure)


def test_explicit_success_outcome_is_preserved():
    recorded = TaskWithResult(
        description="Fetch artifact",
        result="artifact missing",
        outcome="success",
    )
    assert recorded.outcome == "success"
    assert "Outcome: success" in format_task_result(recorded)


def test_temporal_sdk_cancellation_is_recorded_as_cancelled():
    temporal_exceptions = pytest.importorskip("temporalio.exceptions")
    cancelled = temporal_exceptions.CancelledError("worker cancelled")
    activity_cancelled = temporal_exceptions.ActivityError(
        "activity cancelled",
        scheduled_event_id=1,
        started_event_id=2,
        identity="id",
        activity_type="act",
        activity_id="aid",
        retry_state=None,
    )
    activity_cancelled.__cause__ = cancelled

    assert temporal_exceptions.is_cancelled_exception(cancelled)
    assert temporal_exceptions.is_cancelled_exception(activity_cancelled)
    assert worker_outcome_from_result(cancelled) == ("cancelled", "worker cancelled")
    assert worker_outcome_from_result(activity_cancelled) == (
        "cancelled",
        "activity cancelled",
    )


def test_temporal_activity_error_without_cancellation_stays_error():
    temporal_exceptions = pytest.importorskip("temporalio.exceptions")
    activity_failed = temporal_exceptions.ActivityError(
        "activity failed",
        scheduled_event_id=1,
        started_event_id=2,
        identity="id",
        activity_type="act",
        activity_id="aid",
        retry_state=None,
    )
    activity_failed.__cause__ = RuntimeError("boom")

    assert not temporal_exceptions.is_cancelled_exception(activity_failed)
    assert worker_outcome_from_result(activity_failed) == ("error", "activity failed")

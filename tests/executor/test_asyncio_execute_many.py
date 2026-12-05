from types import SimpleNamespace

import pytest

from mcp_agent.executor.executor import AsyncioExecutor, ExecutorConfig
from mcp_agent.tracing.telemetry import telemetry


@pytest.fixture
def executor():
    with telemetry.use_context(SimpleNamespace(tracer=None)):
        yield AsyncioExecutor(config=ExecutorConfig(max_concurrent_activities=2))


def sync_required(value, /, *, destination):
    return value, destination


async def async_required(value, /, *, destination):
    return value, destination


def sync_optional(value="default", /, *, destination):
    return value, destination


async def async_optional(value="default", /, *, destination):
    return value, destination


@pytest.mark.parametrize(
    "worker", [sync_required, async_required, sync_optional, async_optional]
)
@pytest.mark.asyncio
async def test_batch_passes_positional_only_and_keyword_arguments(executor, worker):
    assert await executor.execute_many(
        [worker, worker], "given", destination="out"
    ) == [
        ("given", "out"),
        ("given", "out"),
    ]


@pytest.mark.parametrize("worker", [sync_required, async_required])
@pytest.mark.asyncio
async def test_single_and_stream_pass_the_same_positional_arguments(executor, worker):
    assert await executor.execute(worker, "given", destination="out") == (
        "given",
        "out",
    )
    assert [
        value
        async for value in executor.execute_streaming(
            [worker], "given", destination="out"
        )
    ] == [("given", "out")]


@pytest.mark.parametrize("worker", [sync_optional, async_optional])
@pytest.mark.asyncio
async def test_default_stays_unchanged_when_no_positional_args_are_passed(
    executor, worker
):
    assert await executor.execute_many([worker], destination="out") == [
        ("default", "out")
    ]


@pytest.mark.asyncio
async def test_already_constructed_coroutine_keeps_bound_arguments(executor):
    coro = async_required("bound", destination="explicit")
    assert await executor.execute_many([coro]) == [("bound", "explicit")]


@pytest.mark.asyncio
async def test_real_worker_error_remains_a_result(executor):
    expected = RuntimeError("local worker error")

    async def worker():
        raise expected

    assert await executor.execute_many([worker]) == [expected]


@pytest.mark.asyncio
async def test_mixed_batch_preserves_bound_input_and_result_order(executor):
    error = ValueError("worker failed")

    def failing_worker(value, /, *, destination):
        assert (value, destination) == ("shared", "target")
        raise error

    tasks = [
        async_required("bound", destination="explicit"),
        failing_worker,
        sync_required,
    ]
    assert await executor.execute_many(tasks, "shared", destination="target") == [
        ("bound", "explicit"),
        error,
        ("shared", "target"),
    ]

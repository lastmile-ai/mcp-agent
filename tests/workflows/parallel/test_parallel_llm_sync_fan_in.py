import asyncio

import pytest

from mcp_agent.workflows.parallel.parallel_llm import ParallelLLM


class NonStreamingParallelLLM(ParallelLLM):
    """ParallelLLM on main cannot be constructed until generate_stream is implemented."""

    async def generate_stream(self, *args, **kwargs):
        raise NotImplementedError


def _worker(message):
    return [message]


def _sync_combine(outputs):
    return outputs["_worker"][0].upper()


class _CallableCombine:
    def __call__(self, outputs):
        return outputs["_worker"][0].upper()


async def _async_combine(outputs):
    return outputs["_worker"][0].upper()


def _future_combine(outputs):
    loop = asyncio.get_running_loop()
    future = loop.create_future()
    future.set_result(outputs["_worker"][0].upper())
    return future


def _make(reducer):
    return NonStreamingParallelLLM(
        fan_in_agent=reducer,
        fan_out_functions=[_worker],
        name="reducer",
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reducer",
    [_sync_combine, _CallableCombine(), _async_combine, _future_combine],
    ids=["sync-def", "callable-object", "coroutine", "future"],
)
async def test_generate_accepts_sync_and_async_fan_in_reducers(reducer):
    workflow = _make(reducer)
    assert await workflow.generate("hello") == "HELLO"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reducer",
    [_sync_combine, _CallableCombine(), _async_combine, _future_combine],
    ids=["sync-def", "callable-object", "coroutine", "future"],
)
async def test_generate_str_accepts_sync_and_async_fan_in_reducers(reducer):
    workflow = _make(reducer)
    assert await workflow.generate_str("hello") == "HELLO"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reducer",
    [_sync_combine, _CallableCombine(), _async_combine, _future_combine],
    ids=["sync-def", "callable-object", "coroutine", "future"],
)
async def test_generate_structured_accepts_sync_and_async_fan_in_reducers(reducer):
    workflow = _make(reducer)
    assert await workflow.generate_structured("hello", str) == "HELLO"


class _EmptySizedCombine:
    """Callable reducer that defines __len__ and currently holds zero entries.

    It is falsy, so a truthiness check on fan_in_fn would skip it and fall
    through to the agent aggregator, which is None.
    """

    def __init__(self):
        self.calls = 0

    def __len__(self):
        return 0

    def __call__(self, outputs):
        self.calls += 1
        return outputs["_worker"][0].upper()


class _EmptySizedFutureCombine(_EmptySizedCombine):
    def __call__(self, outputs):
        self.calls += 1
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        future.set_result(outputs["_worker"][0].upper())
        return future


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reducer_cls",
    [_EmptySizedCombine, _EmptySizedFutureCombine],
    ids=["direct-value", "future"],
)
async def test_generate_runs_falsy_callable_fan_in_reducer(reducer_cls):
    reducer = reducer_cls()
    workflow = _make(reducer)
    assert await workflow.generate("hello") == "HELLO"
    assert reducer.calls == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reducer_cls",
    [_EmptySizedCombine, _EmptySizedFutureCombine],
    ids=["direct-value", "future"],
)
async def test_generate_str_runs_falsy_callable_fan_in_reducer(reducer_cls):
    reducer = reducer_cls()
    workflow = _make(reducer)
    assert await workflow.generate_str("hello") == "HELLO"
    assert reducer.calls == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reducer_cls",
    [_EmptySizedCombine, _EmptySizedFutureCombine],
    ids=["direct-value", "future"],
)
async def test_generate_structured_runs_falsy_callable_fan_in_reducer(reducer_cls):
    reducer = reducer_cls()
    workflow = _make(reducer)
    assert await workflow.generate_structured("hello", str) == "HELLO"
    assert reducer.calls == 1

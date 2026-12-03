"""Regression tests for positional argument forwarding in AsyncioExecutor.execute_many."""

import asyncio
from types import SimpleNamespace

import pytest

from mcp_agent.executor.executor import AsyncioExecutor
from mcp_agent.tracing.telemetry import telemetry


def _run(coro):
    with telemetry.use_context(SimpleNamespace(tracer=None)):
        return asyncio.run(coro)


def test_execute_many_forwards_positional_args_to_async_worker():
    async def worker(value, /, *, destination):
        return value, destination

    results = _run(AsyncioExecutor().execute_many([worker], "given", destination="out"))

    assert results == [("given", "out")]


def test_execute_many_forwards_positional_args_to_defaulted_worker():
    async def worker(value="default", /, *, destination):
        return value, destination

    results = _run(AsyncioExecutor().execute_many([worker], "given", destination="out"))

    assert results == [("given", "out")]


def test_execute_many_forwards_positional_args_to_sync_worker():
    def worker(value, /, *, destination):
        return value, destination

    results = _run(AsyncioExecutor().execute_many([worker], "given", destination="out"))

    assert results == [("given", "out")]


def test_execute_many_forwards_positional_args_to_every_task():
    async def worker(value, /, *, destination):
        return value, destination

    results = _run(
        AsyncioExecutor().execute_many(
            [worker, worker, worker], "given", destination="out"
        )
    )

    assert results == [("given", "out")] * 3


def test_execute_many_still_supports_kwargs_only_workers():
    async def worker(*, destination):
        return destination

    results = _run(AsyncioExecutor().execute_many([worker], destination="out"))

    assert results == ["out"]


def test_execute_many_still_supports_prebound_coroutines():
    async def worker(value, /):
        return value

    results = _run(AsyncioExecutor().execute_many([worker("already-bound")]))

    assert results == ["already-bound"]


def test_execute_many_still_returns_worker_errors():
    async def worker(value, /):
        raise ValueError(value)

    (result,) = _run(AsyncioExecutor().execute_many([worker], "boom"))

    assert isinstance(result, ValueError)
    assert str(result) == "boom"


@pytest.mark.parametrize("count", [0, 1, 3])
def test_execute_many_matches_execute_for_each_task(count):
    async def worker(value, /, *, destination):
        return value, destination

    executor = AsyncioExecutor()
    tasks = [worker] * count

    with telemetry.use_context(SimpleNamespace(tracer=None)):
        batch = asyncio.run(executor.execute_many(tasks, "given", destination="out"))
        single = asyncio.run(executor.execute(worker, "given", destination="out"))

    assert batch == [single] * count

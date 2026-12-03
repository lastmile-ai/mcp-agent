import asyncio
import inspect
from builtins import anext
from types import SimpleNamespace

import pytest

from mcp_agent.executor.executor import AsyncioExecutor, ExecutorConfig
from mcp_agent.tracing.telemetry import telemetry


@pytest.fixture
def executor():
    with telemetry.use_context(SimpleNamespace(tracer=None)):
        yield AsyncioExecutor()


@pytest.mark.asyncio
@pytest.mark.parametrize("exit_mode", ["close", "cancel"])
async def test_stream_exit_waits_for_started_worker_cleanup(executor, exit_mode):
    started = asyncio.Event()
    release = asyncio.Event()
    finalized = asyncio.Event()
    side_effects = []

    async def worker():
        started.set()
        try:
            await release.wait()
            side_effects.append("finished")
        finally:
            await asyncio.sleep(0)
            finalized.set()

    async def first():
        await started.wait()
        return "first"

    stream = executor.execute_streaming([first, worker])
    try:
        assert await asyncio.wait_for(anext(stream), 2) == "first"
        if exit_mode == "close":
            await asyncio.wait_for(stream.aclose(), 2)
        else:
            waiting = asyncio.create_task(anext(stream))
            # Let the consumer enter its wait for the remaining worker.
            await asyncio.sleep(0)
            waiting.cancel()
            with pytest.raises(asyncio.CancelledError):
                await waiting
        assert finalized.is_set()
        assert side_effects == []
    finally:
        release.set()
        await asyncio.wait_for(finalized.wait(), 2)
        await stream.aclose()


@pytest.mark.asyncio
async def test_stream_cancel_before_any_result_waits_for_cleanup(executor):
    started = asyncio.Event()
    release = asyncio.Event()
    finalized = asyncio.Event()

    async def worker():
        started.set()
        try:
            await release.wait()
            return "result"
        finally:
            await asyncio.sleep(0)
            finalized.set()

    stream = executor.execute_streaming([worker])
    waiting = asyncio.create_task(anext(stream))
    try:
        await asyncio.wait_for(started.wait(), 2)
        waiting.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiting
        assert finalized.is_set()
    finally:
        release.set()
        await asyncio.wait_for(finalized.wait(), 2)
        await stream.aclose()


@pytest.mark.asyncio
async def test_stream_drains_results_and_task_errors(executor):
    error = ValueError("worker failed")

    async def success():
        return "result"

    async def failure():
        raise error

    results = [
        result async for result in executor.execute_streaming([success, failure])
    ]
    assert len(results) == 2
    assert "result" in results
    assert error in results


@pytest.mark.asyncio
async def test_stream_empty_tasks(executor):
    assert [result async for result in executor.execute_streaming([])] == []


@pytest.mark.asyncio
async def test_stream_yields_completed_result_without_waiting_for_sibling(executor):
    release = asyncio.Event()
    finalized = asyncio.Event()

    async def first():
        return "first"

    async def second():
        try:
            await release.wait()
            return "second"
        finally:
            finalized.set()

    stream = executor.execute_streaming([first, second])
    try:
        assert await asyncio.wait_for(anext(stream), 2) == "first"
        assert not finalized.is_set()
        release.set()
        assert await asyncio.wait_for(anext(stream), 2) == "second"
        with pytest.raises(StopAsyncIteration):
            await anext(stream)
        assert finalized.is_set()
    finally:
        release.set()
        await stream.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("exit_mode", ["close", "cancel"])
async def test_stream_exit_closes_unstarted_queued_coroutines(exit_mode):
    with telemetry.use_context(SimpleNamespace(tracer=None)):
        limited_executor = AsyncioExecutor(
            config=ExecutorConfig(max_concurrent_activities=1)
        )
        started = asyncio.Event()
        release = asyncio.Event()
        finalized = asyncio.Event()
        tail_ran = []

        async def first():
            return "first"

        async def second():
            started.set()
            try:
                await release.wait()
                return "second"
            finally:
                await asyncio.sleep(0)
                finalized.set()

        async def tail():
            tail_ran.append("ran")
            return "tail"

        async def follow_up():
            return "follow-up"

        tail_coro = tail()
        stream = limited_executor.execute_streaming([first(), second(), tail_coro])
        try:
            assert await asyncio.wait_for(anext(stream), 2) == "first"
            await asyncio.wait_for(started.wait(), 2)
            if exit_mode == "close":
                await asyncio.wait_for(stream.aclose(), 2)
            else:
                waiting = asyncio.create_task(anext(stream))
                await asyncio.sleep(0)
                waiting.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await waiting
            assert finalized.is_set()
            assert tail_ran == []
            assert inspect.getcoroutinestate(tail_coro) == inspect.CORO_CLOSED
            assert [
                result async for result in limited_executor.execute_streaming([follow_up])
            ] == ["follow-up"]
        finally:
            release.set()
            if inspect.getcoroutinestate(tail_coro) == inspect.CORO_CREATED:
                tail_coro.close()
            await stream.aclose()


@pytest.mark.asyncio
async def test_stream_exit_does_not_invoke_queued_async_callable():
    with telemetry.use_context(SimpleNamespace(tracer=None)):
        limited_executor = AsyncioExecutor(
            config=ExecutorConfig(max_concurrent_activities=1)
        )
        started = asyncio.Event()
        release = asyncio.Event()
        finalized = asyncio.Event()
        tail_ran = []

        async def first():
            return "first"

        async def second():
            started.set()
            try:
                await release.wait()
                return "second"
            finally:
                await asyncio.sleep(0)
                finalized.set()

        async def tail():
            tail_ran.append("ran")
            return "tail"

        stream = limited_executor.execute_streaming([first, second, tail])
        try:
            assert await asyncio.wait_for(anext(stream), 2) == "first"
            await asyncio.wait_for(started.wait(), 2)
            await asyncio.wait_for(stream.aclose(), 2)
            assert finalized.is_set()
            assert tail_ran == []
        finally:
            release.set()
            await stream.aclose()

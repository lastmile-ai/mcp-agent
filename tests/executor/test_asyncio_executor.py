import asyncio
from contextvars import ContextVar
from threading import get_ident

import pytest
from opentelemetry import baggage, context

from mcp_agent.executor.executor import AsyncioExecutor


@pytest.mark.asyncio
async def test_sync_tasks_inherit_their_callers_context():
    executor = AsyncioExecutor()
    request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
    loop_thread = get_ident()

    def work(prefix, *, suffix):
        assert get_ident() != loop_thread
        value = request_id.get()
        request_id.set("worker")
        return f"{prefix}{value}{suffix}"

    async def submit(value):
        token = request_id.set(value)
        try:
            result = await executor.execute(work, "[", suffix="]")
            assert request_id.get() == value
            return result
        finally:
            request_id.reset(token)

    assert await asyncio.gather(submit("a"), submit("b")) == ["[a]", "[b]"]


@pytest.mark.asyncio
async def test_mixed_batch_sees_the_same_tracing_baggage():
    executor = AsyncioExecutor()

    def sync_task():
        return baggage.get_baggage("workflow")

    async def async_task():
        return baggage.get_baggage("workflow")

    token = context.attach(baggage.set_baggage("workflow", "example"))
    try:
        results = await executor.execute_many([sync_task, async_task])
    finally:
        context.detach(token)

    assert results == ["example", "example"]

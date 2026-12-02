import asyncio
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from mcp_agent.executor.executor import AsyncioExecutor, ExecutorConfig
from mcp_agent.tracing.telemetry import telemetry


@pytest.mark.parametrize("limit", [0, -1, -10])
def test_config_rejects_nonpositive_concurrency(limit):
    with pytest.raises(ValidationError, match="max_concurrent_activities"):
        ExecutorConfig(max_concurrent_activities=limit)


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [None, 1, 2])
async def test_config_preserves_valid_concurrency_bounds(limit):
    executor = AsyncioExecutor(config=ExecutorConfig(max_concurrent_activities=limit))
    release = asyncio.Event()
    filled = asyncio.Event()
    active = 0
    peak = 0
    expected = 4 if limit is None else limit

    async def work():
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        if active >= expected:
            filled.set()
        try:
            await release.wait()
            return "done"
        finally:
            active -= 1

    with telemetry.use_context(SimpleNamespace(tracer=None)):
        batch = asyncio.create_task(executor.execute_many([work] * 4))
        try:
            await asyncio.wait_for(filled.wait(), 2)
            # Give every scheduled worker a chance to acquire a permit.
            await asyncio.sleep(0)
            assert active == expected
        finally:
            release.set()
            results = await asyncio.wait_for(batch, 2)
    assert results == ["done"] * 4
    assert peak == expected
    assert active == 0


def test_default_config_is_unbounded():
    assert ExecutorConfig().max_concurrent_activities is None

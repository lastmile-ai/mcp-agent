import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from mcp.types import Prompt, Resource

from mcp_agent.mcp.mcp_aggregator import MCPAggregator


@pytest.fixture
def aggregator(monkeypatch):
    class Registry:
        def get_server_config(self, _name):
            return SimpleNamespace(allowed_tools=None)

    context = SimpleNamespace(
        tracer=None, tracing_enabled=False, server_registry=Registry()
    )
    result = MCPAggregator(
        ["svc", "peer"], connection_persistence=False, context=context
    )
    monkeypatch.setattr("mcp_agent.mcp.mcp_aggregator.logger", Mock())
    result.initialized = True
    return result


def captured(server, label):
    return (
        server,
        [],
        [Prompt(name=label)],
        [Resource(name=label, uri=f"file:///{label}")],
    )


async def catalogs(aggregator, server=None):
    return (
        {x.name for x in (await aggregator.list_prompts(server)).prompts},
        {x.name for x in (await aggregator.list_resources(server)).resources},
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel", [None, "running", "queued"])
async def test_targeted_order_and_peer_parallelism(aggregator, monkeypatch, cancel):
    first_captured = asyncio.Event()
    release_first = asyncio.Event()
    second_attempting = asyncio.Event()
    second_entered_fetch = asyncio.Event()
    calls = 0

    async def fetch(server, **_options):
        nonlocal calls
        if server == "peer":
            return captured(server, "keep")
        calls += 1
        if calls == 1:
            snapshot = captured(server, "old")
            first_captured.set()
            await release_first.wait()
            return snapshot
        second_entered_fetch.set()
        return captured(server, "new")

    async def second():
        second_attempting.set()
        await aggregator.refresh("svc")

    monkeypatch.setattr(aggregator, "_fetch_capabilities", fetch)
    a = asyncio.create_task(aggregator.refresh("svc"))
    b = None
    try:
        await asyncio.wait_for(first_captured.wait(), 3)
        b = asyncio.create_task(second())
        await asyncio.wait_for(second_attempting.wait(), 3)
        await asyncio.wait_for(aggregator.refresh("peer"), 3)
        assert not second_entered_fetch.is_set()
        if cancel == "running":
            a.cancel()
            with pytest.raises(asyncio.CancelledError):
                await a
        elif cancel == "queued":
            b.cancel()
            with pytest.raises(asyncio.CancelledError):
                await b
            assert calls == 1
        release_first.set()
        await asyncio.wait_for(asyncio.gather(a, b, return_exceptions=True), 3)
        if cancel == "queued":
            await asyncio.wait_for(aggregator.refresh("svc"), 3)
        assert calls == 2
        assert await catalogs(aggregator, "svc") == ({"svc_new"}, {"svc_new"})
        assert await catalogs(aggregator) == (
            {"svc_new", "peer_keep"},
            {"svc_new", "peer_keep"},
        )
    finally:
        release_first.set()
        await asyncio.gather(*(task for task in (a, b) if task), return_exceptions=True)

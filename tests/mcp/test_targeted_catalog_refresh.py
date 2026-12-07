"""Targeted refresh through two local stdio peers, without a model."""

import asyncio
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from mcp_agent.config import MCPServerSettings, MCPSettings, Settings
from mcp_agent.mcp.mcp_aggregator import MCPAggregator
from mcp_agent.mcp.mcp_server_registry import ServerRegistry

SERVER = """
import asyncio
import json
from pathlib import Path
import sys

from mcp.server.lowlevel.server import Server
from mcp.server.stdio import stdio_server
from mcp.shared.exceptions import McpError
from mcp.types import (
    INTERNAL_ERROR, ErrorData, ListPromptsRequest, ListPromptsResult,
    ListResourcesRequest, ListResourcesResult, Prompt, Resource, ServerResult,
)

state_path = Path(sys.argv[1])
server = Server("catalog-fixture")

def page(request, kind):
    state = json.loads(state_path.read_text())
    mode = state[kind]
    cursor = request.params and request.params.cursor
    if mode == "first_error" or (mode == "later_error" and cursor):
        raise McpError(ErrorData(code=INTERNAL_ERROR, message="fixture page failure"))
    if mode == "paginated":
        return (["retained"], None) if cursor else (["new"], "next")
    names = {"old": ["old", "retained"], "new": ["new", "retained"],
             "empty": [], "later_error": ["partial"]}[mode]
    return names, "next" if mode == "later_error" else None

async def prompts(request):
    names, cursor = page(request, "prompts")
    return ServerResult(ListPromptsResult(
        prompts=[Prompt(name=name) for name in names], nextCursor=cursor
    ))

async def resources(request):
    names, cursor = page(request, "resources")
    return ServerResult(ListResourcesResult(
        resources=[Resource(name=name, uri=f"fixture://catalog/{name}") for name in names],
        nextCursor=cursor
    ))

server.request_handlers[ListPromptsRequest] = prompts
server.request_handlers[ListResourcesRequest] = resources

async def main():
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())

asyncio.run(main())
"""


@pytest.fixture
def stdio_peers(tmp_path: Path):
    server_path = tmp_path / "fixture.py"
    server_path.write_text(SERVER, encoding="utf-8")
    states = {peer: tmp_path / f"{peer}.json" for peer in ("a", "b")}
    for state in states.values():
        state.write_text(json.dumps({"prompts": "old", "resources": "old"}))
    settings = Settings(
        mcp=MCPSettings(
            servers={
                peer: MCPServerSettings(
                    command=sys.executable,
                    args=[str(server_path), str(state)],
                    env={"PYTHONPATH": os.environ.get("PYTHONPATH", "")},
                )
                for peer, state in states.items()
            }
        )
    )
    context = SimpleNamespace(
        tracer=None, tracing_enabled=False, server_registry=ServerRegistry(settings)
    )
    return context, states


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("new", {"new", "retained"}),
        ("paginated", {"new", "retained"}),
        ("empty", set()),
        ("first_error", {"old", "retained"}),
        ("later_error", {"old", "retained"}),
    ],
)
@pytest.mark.parametrize("kind", ["prompts", "resources"])
async def test_targeted_refresh_replaces_only_complete_catalogs(
    stdio_peers, mode: str, kind: str, expected: set[str]
):
    context, states = stdio_peers
    other = "prompts" if kind == "resources" else "resources"

    async def names(aggregator, catalog, scope=None):
        result = await getattr(aggregator, f"list_{catalog}")(scope)
        return {record.name for record in getattr(result, catalog)}

    async with MCPAggregator(["a", "b"], context=context) as aggregator:
        assert await names(aggregator, kind) == {
            "a_old",
            "a_retained",
            "b_old",
            "b_retained",
        }
        states["a"].write_text(json.dumps({kind: mode, other: "new"}))
        await aggregator.refresh(server_name="a")
        scoped = {f"a_{name}" for name in expected}
        assert await names(aggregator, kind, "a") == scoped
        assert await names(aggregator, kind) == scoped | {"b_old", "b_retained"}
        assert await names(aggregator, other) == {
            "a_new",
            "a_retained",
            "b_old",
            "b_retained",
        }
        states["a"].write_text(json.dumps({"prompts": "new", "resources": "new"}))
        await aggregator.refresh(server_name="a")
        assert await names(aggregator, kind) == {
            "a_new",
            "a_retained",
            "b_old",
            "b_retained",
        }


@pytest.mark.asyncio
@pytest.mark.parametrize("persistent", [False, True])
async def test_overlapping_refreshes_commit_real_stdio_catalogs_in_order(
    monkeypatch, stdio_peers, persistent: bool
):
    context, states = stdio_peers
    first_read = asyncio.Event()
    release_first = asyncio.Event()
    second_attempting = asyncio.Event()
    second_read_started = asyncio.Event()

    async with MCPAggregator(
        ["a", "b"], context=context, connection_persistence=persistent
    ) as aggregator:
        read = aggregator._fetch_capabilities

        async def controlled_read(server, **kwargs):
            if server != "a":
                return await read(server, **kwargs)
            if first_read.is_set():
                second_read_started.set()
                return await read(server, **kwargs)
            result = await read(server, **kwargs)
            # Delay only publishing the snapshot, not any protocol operation.
            first_read.set()
            await release_first.wait()
            return result

        async def later_refresh():
            second_attempting.set()
            await aggregator.refresh("a")

        monkeypatch.setattr(aggregator, "_fetch_capabilities", controlled_read)

        async def overlap():
            first = asyncio.create_task(aggregator.refresh("a"))
            later = None
            try:
                await first_read.wait()
                states["a"].write_text(
                    json.dumps({"prompts": "new", "resources": "paginated"})
                )
                later = asyncio.create_task(later_refresh())
                await second_attempting.wait()
                # Real I/O with a different server can complete while a waits.
                states["b"].write_text(
                    json.dumps({"prompts": "new", "resources": "empty"})
                )
                await aggregator.refresh("b")
                if second_read_started.is_set():
                    # On the no-lock control, commit the newer read first.
                    await later
                release_first.set()
                await asyncio.gather(first, later)
            finally:
                release_first.set()
                tasks = [first] if later is None else [first, later]
                for task in tasks:
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)

        await asyncio.wait_for(overlap(), timeout=15)

        assert {p.name for p in (await aggregator.list_prompts("a")).prompts} == {
            "a_new",
            "a_retained",
        }
        assert {p.name for p in (await aggregator.list_prompts()).prompts} == {
            "a_new",
            "a_retained",
            "b_new",
            "b_retained",
        }
        assert {r.name for r in (await aggregator.list_resources("a")).resources} == {
            "a_new",
            "a_retained",
        }
        assert {r.name for r in (await aggregator.list_resources()).resources} == {
            "a_new",
            "a_retained",
        }

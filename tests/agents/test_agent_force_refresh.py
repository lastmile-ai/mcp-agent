import sys
import textwrap
from pathlib import Path

import pytest

from mcp_agent.agents.agent import Agent
from mcp_agent.app import MCPApp
from mcp_agent.config import MCPServerSettings, MCPSettings, Settings

DUMMY_STDIO_SERVER = textwrap.dedent(
    """
    import asyncio
    import sys
    from pathlib import Path
    import mcp.types as types
    from mcp.server.lowlevel import Server
    from mcp.server.stdio import stdio_server

    log_file = Path(sys.argv[1])
    counter = 0

    def record(event: str) -> None:
        with log_file.open("a", encoding="utf-8") as f:
            f.write(event + "\\n")

    server = Server("dummy-local")

    @server.list_tools()
    async def handle_list_tools() -> list[types.Tool]:
        global counter
        counter += 1
        record(f"list:{counter}")
        return [
            types.Tool(
                name=f"step_{counter}",
                description="dummy tool",
                inputSchema={"type": "object", "properties": {}},
            )
        ]

    async def main() -> None:
        record("start")
        try:
            async with stdio_server() as (read_stream, write_stream):
                await server.run(
                    read_stream,
                    write_stream,
                    server.create_initialization_options(),
                )
        finally:
            record("stop")

    asyncio.run(main())
    """
)


def _make_app(tmp_path: Path) -> tuple[MCPApp, Path]:
    server_script = tmp_path / "dummy_stdio_server.py"
    event_log = tmp_path / "events.log"
    server_script.write_text(DUMMY_STDIO_SERVER, encoding="utf-8")

    settings = Settings(
        execution_engine="asyncio",
        mcp=MCPSettings(
            servers={
                "local": MCPServerSettings(
                    command=sys.executable,
                    args=[str(server_script), str(event_log)],
                )
            }
        ),
    )
    return MCPApp(name="test_force_refresh", settings=settings), event_log


@pytest.mark.asyncio
async def test_agent_force_refresh_updates_tools_without_leaking_ownership(
    tmp_path: Path,
):
    app, event_log = _make_app(tmp_path)

    async with app.run() as running_app:
        agent = Agent(name="one", server_names=["local"], context=running_app.context)
        await agent.initialize()
        await agent.initialize(force=True)

        assert agent._agent_tasks.agent_refcounts["one"] == 1
        assert running_app.context._mcp_connection_manager_ref_count == 1

        tools = await agent.list_tools()
        tool_names = [t.name for t in tools.tools]
        assert any("step_2" in name for name in tool_names), f"Got tools: {tool_names}"

        await agent.shutdown()

        events = event_log.read_text(encoding="utf-8").splitlines()
        assert events == ["start", "list:1", "list:2", "stop"], f"Got events: {events}"


@pytest.mark.asyncio
async def test_agent_repeated_force_refresh_keeps_single_ownership(tmp_path: Path):
    app, event_log = _make_app(tmp_path)

    async with app.run() as running_app:
        agent = Agent(name="one", server_names=["local"], context=running_app.context)
        await agent.initialize()
        await agent.initialize(force=True)
        await agent.initialize(force=True)

        assert agent._agent_tasks.agent_refcounts["one"] == 1
        assert running_app.context._mcp_connection_manager_ref_count == 1

        tools = await agent.list_tools()
        tool_names = [t.name for t in tools.tools]
        assert any("step_3" in name for name in tool_names), f"Got tools: {tool_names}"

        await agent.shutdown()

        events = event_log.read_text(encoding="utf-8").splitlines()
        assert events == ["start", "list:1", "list:2", "list:3", "stop"], (
            f"Got events: {events}"
        )


@pytest.mark.asyncio
async def test_agent_initial_force_initialize_acquires_single_ownership(tmp_path: Path):
    app, event_log = _make_app(tmp_path)

    async with app.run() as running_app:
        agent = Agent(name="one", server_names=["local"], context=running_app.context)
        await agent.initialize(force=True)

        assert agent._agent_tasks.agent_refcounts["one"] == 1
        assert running_app.context._mcp_connection_manager_ref_count == 1

        tools = await agent.list_tools()
        tool_names = [t.name for t in tools.tools]
        assert any("step_1" in name for name in tool_names), f"Got tools: {tool_names}"

        await agent.shutdown()

        events = event_log.read_text(encoding="utf-8").splitlines()
        assert events == ["start", "list:1", "stop"], f"Got events: {events}"

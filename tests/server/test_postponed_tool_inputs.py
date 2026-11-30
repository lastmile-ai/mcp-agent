import sys
import types
import inspect

import pytest
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.tools import Tool

from mcp_agent.app import MCPApp
from mcp_agent.config import Settings
from mcp_agent.server.tool_adapter import create_tool_adapter_signature
from mcp_agent.server.tool_adapter import resolve_tool_input_signature


def test_type_checking_only_app_context_is_not_resolved():
    module = types.ModuleType("type_checking_context")
    exec(
        "from __future__ import annotations\n"
        "from typing import TYPE_CHECKING\n"
        "if TYPE_CHECKING:\n"
        "    from mcp_agent.core.context import Context\n"
        "async def tool(value: str, app_ctx: Context) -> str:\n"
        "    return value\n",
        module.__dict__,
    )
    signature = resolve_tool_input_signature(
        inspect.signature(module.tool), module.tool
    )
    assert list(signature.parameters) == ["value"]
    adapter = create_tool_adapter_signature(module.tool, "tool")
    assert "app_ctx" not in Tool.from_function(adapter).parameters["properties"]


@pytest.fixture(params=[True, False], ids=["postponed", "eager"])
def source_module(request):
    module = types.ModuleType("postponed_input_fixture")
    sys.modules[module.__name__] = module
    exec(
        ("from __future__ import annotations\n" if request.param else "")
        + "from pydantic import BaseModel\n"
        "class Payload(BaseModel):\n    code: str\n"
        "async def read_code(payload: Payload) -> str:\n    return payload.code\n",
        module.__dict__,
    )
    yield module
    sys.modules.pop(module.__name__, None)


@pytest.mark.parametrize("decorator", ["tool", "async_tool"])
def test_postponed_model_input_registers(source_module, decorator):
    fn = source_module.read_code
    expected = Tool.from_function(fn).parameters
    app = MCPApp(
        name="postponed-input",
        settings=Settings(execution_engine="asyncio"),
        mcp=FastMCP("test"),
    )
    assert getattr(app, decorator)(name="read_code")(fn) is fn
    actual = Tool.from_function(
        create_tool_adapter_signature(fn, "read_code")
    ).parameters
    assert actual == expected


@pytest.mark.asyncio
async def test_adapter_validates_model_input(source_module):
    fn = source_module.read_code
    adapter = create_tool_adapter_signature(fn, "read_code")
    tool = Tool.from_function(adapter)
    parsed = tool.fn_metadata.arg_model.model_validate({"payload": {"code": "ok"}})
    assert isinstance(parsed.payload, source_module.Payload)
    assert await fn(parsed.payload) == "ok"


@pytest.mark.parametrize("decorator", ["tool", "async_tool"])
def test_registered_server_tool_keeps_input_schema(source_module, decorator):
    from types import SimpleNamespace
    from mcp_agent.core.context import Context
    from mcp_agent.server.app_server import create_declared_function_tools

    mcp = FastMCP("wire")
    app = MCPApp(
        name="postponed", settings=Settings(execution_engine="asyncio"), mcp=mcp
    )
    getattr(app, decorator)(name="read_code")(source_module.read_code)
    context = Context()
    mcp._mcp_agent_app = app
    create_declared_function_tools(
        mcp, SimpleNamespace(context=context, workflows=app.workflows)
    )
    tool = mcp._tool_manager.get_tool("read_code")
    assert tool is not None
    assert tool.parameters["$defs"]["Payload"]["properties"]["code"]["type"] == "string"


@pytest.mark.parametrize("context_name", ["ctx", "context"])
def test_postponed_context_input_registers(source_module, context_name):
    exec(
        "from __future__ import annotations\n"
        "from mcp.server.fastmcp import Context\n"
        f"async def with_context(payload: Payload, {context_name}: Context) -> str:\n"
        "    return payload.code\n",
        source_module.__dict__,
    )
    adapter = create_tool_adapter_signature(source_module.with_context, "with_context")
    assert (
        Tool.from_function(adapter).parameters
        == Tool.from_function(source_module.with_context).parameters
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("decorator", ["tool", "async_tool"])
async def test_postponed_fast_context_alias_invokes_with_request_context(
    source_module, decorator
):
    import asyncio
    from types import SimpleNamespace
    from mcp.server.fastmcp import Context as FastMCPContext
    from mcp_agent.executor.workflow_registry import InMemoryWorkflowRegistry
    from mcp_agent.server.app_server import (
        create_declared_function_tools,
        create_workflow_tools,
    )

    is_postponed = isinstance(
        source_module.read_code.__annotations__.get("payload"), str
    )
    if is_postponed:
        exec(
            "from __future__ import annotations\n"
            "from typing import TYPE_CHECKING\n"
            "from mcp.server.fastmcp import Context as FastContext\n"
            "if TYPE_CHECKING:\n"
            "    from mcp_agent.core.context import Context as AppContext\n"
            "async def sample(\n"
            "    payload: Payload,\n"
            "    ctx: FastContext,\n"
            "    app_ctx: AppContext | None = None,\n"
            ") -> dict:\n"
            '    return {"value": payload.code, "request_id": ctx.request_id, "has_app_ctx": app_ctx is not None}\n',
            source_module.__dict__,
        )
    else:
        exec(
            "from mcp.server.fastmcp import Context as FastContext\n"
            "from mcp_agent.core.context import Context as AppContext\n"
            "async def sample(\n"
            "    payload: Payload,\n"
            "    ctx: FastContext,\n"
            "    app_ctx: AppContext | None = None,\n"
            ") -> dict:\n"
            '    return {"value": payload.code, "request_id": ctx.request_id, "has_app_ctx": app_ctx is not None}\n',
            source_module.__dict__,
        )

    mcp = FastMCP("wire")
    app = MCPApp(
        name="postponed-invoke",
        settings=Settings(execution_engine="asyncio"),
        mcp=mcp,
    )
    await app.initialize()
    try:
        getattr(app, decorator)(name="sample")(source_module.sample)
        app.context.workflow_registry = InMemoryWorkflowRegistry()
        server_context = SimpleNamespace(
            context=app.context,
            workflows=app.workflows,
            workflow_registry=app.context.workflow_registry,
        )
        mcp._mcp_agent_app = app
        create_workflow_tools(mcp, server_context)
        create_declared_function_tools(mcp, server_context)

        tool = mcp._tool_manager.get_tool("sample")
        assert tool is not None
        assert list(tool.parameters["properties"]) == ["payload"]

        def _make_fast_ctx(request_id: str) -> FastMCPContext:
            request_ctx = SimpleNamespace(
                request_id=request_id,
                lifespan_context=server_context,
            )
            return FastMCPContext(request_context=request_ctx, fastmcp=mcp)

        results = []
        for req_id in ("req-1", "req-2"):
            out = await tool.run(
                {"payload": {"code": f"v-{req_id}"}}, context=_make_fast_ctx(req_id)
            )
            if decorator == "async_tool":
                run_id = out["run_id"]
                for _ in range(200):
                    status = await app.context.workflow_registry.get_workflow_status(
                        run_id
                    )
                    if status.get("completed"):
                        break
                    await asyncio.sleep(0.01)
                assert status.get("completed") is True, status
                assert status.get("error") in (None, ""), status
                payload = status["result"]
                out = (
                    payload["value"]
                    if isinstance(payload, dict) and "value" in payload
                    else payload
                )
            results.append(out)

        assert results == [
            {"value": "v-req-1", "request_id": "req-1", "has_app_ctx": True},
            {"value": "v-req-2", "request_id": "req-2", "has_app_ctx": True},
        ]
    finally:
        await app.cleanup()

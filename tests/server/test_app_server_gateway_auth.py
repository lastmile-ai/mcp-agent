"""Regression tests for fail-closed auth on internal HTTP routes (issue #857)."""

from starlette.requests import Request
from starlette.testclient import TestClient

from mcp_agent.server import app_server


def _make_request(headers=None):
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/x",
        "headers": [
            (k.lower().encode(), v.encode()) for k, v in (headers or {}).items()
        ],
        "query_string": b"",
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
        "scheme": "http",
        "http_version": "1.1",
    }
    return Request(scope)


def test_check_gateway_auth_rejects_when_token_unset(monkeypatch):
    monkeypatch.delenv("MCP_GATEWAY_TOKEN", raising=False)
    response = app_server._check_gateway_auth(_make_request())
    assert response is not None
    assert response.status_code == 401


def test_check_gateway_auth_rejects_wrong_token(monkeypatch):
    monkeypatch.setenv("MCP_GATEWAY_TOKEN", "secret")
    response = app_server._check_gateway_auth(
        _make_request({"Authorization": "Bearer wrong"})
    )
    assert response is not None
    assert response.status_code == 401


def test_check_gateway_auth_accepts_matching_bearer(monkeypatch):
    monkeypatch.setenv("MCP_GATEWAY_TOKEN", "secret")
    response = app_server._check_gateway_auth(
        _make_request({"Authorization": "Bearer secret"})
    )
    assert response is None


def test_check_gateway_auth_accepts_matching_header(monkeypatch):
    monkeypatch.setenv("MCP_GATEWAY_TOKEN", "secret")
    response = app_server._check_gateway_auth(
        _make_request({"X-MCP-Gateway-Token": "secret"})
    )
    assert response is None


def test_internal_route_requires_gateway_token(monkeypatch):
    """Without MCP_GATEWAY_TOKEN, internal routes must fail closed with 401."""
    monkeypatch.delenv("MCP_GATEWAY_TOKEN", raising=False)
    from mcp_agent.app import MCPApp

    app = MCPApp(name="gateway-auth-test")
    mcp = app_server.create_mcp_server_for_app(app)
    with TestClient(mcp.streamable_http_app(), raise_server_exceptions=False) as client:
        response = client.post(
            "/internal/workflows/log",
            json={
                "execution_id": "test-run",
                "level": "info",
                "namespace": "test",
                "message": "hello",
                "data": {},
            },
        )
    assert response.status_code == 401


def test_internal_route_accepts_valid_gateway_token(monkeypatch):
    monkeypatch.setenv("MCP_GATEWAY_TOKEN", "secret")
    from mcp_agent.app import MCPApp

    app = MCPApp(name="gateway-auth-test")
    mcp = app_server.create_mcp_server_for_app(app)
    with TestClient(mcp.streamable_http_app(), raise_server_exceptions=False) as client:
        response = client.post(
            "/internal/workflows/log",
            json={
                "execution_id": "test-run",
                "level": "info",
                "namespace": "test",
                "message": "hello",
                "data": {},
            },
            headers={"X-MCP-Gateway-Token": "secret"},
        )
    assert response.status_code != 401

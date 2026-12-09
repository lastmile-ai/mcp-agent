# MCP Floo example

This example shows an mcp-agent agent connected to [Floo](https://getfloo.com), a remote MCP server for shipping and running production web apps: hosting, Postgres, auth, scheduled jobs and storage, managed through MCP.

The agent connects to Floo's hosted server (`https://api.getfloo.com/mcp`, Streamable HTTP transport), lists its tools (including `list_orgs`, `list_apps`, `create_app`, `plan_deploy`, `list_deploys`, `get_logs` and `set_env_var`), and then uses an LLM to report your organizations, apps and latest deploy status. From there you can ask the agent to create an app, plan and run a deploy, set environment variables, or read logs.

Floo docs for the MCP server: https://getfloo.com/docs/guides/mcp

## `1` App set up

First, clone the repo and navigate to the `mcp_floo` example:

```bash
git clone https://github.com/lastmile-ai/mcp-agent.git
cd mcp-agent/examples/mcp/mcp_floo/
```

Install `uv` (if you don't have it):

```bash
pip install uv
```

Sync `mcp-agent` project dependencies:

```bash
uv sync
```

Install requirements specific to this example:

```bash
uv pip install -r requirements.txt
```

## `2` Set up secrets and environment variables

Copy and configure your secrets and env variables:

```bash
cp mcp_agent.secrets.yaml.example mcp_agent.secrets.yaml
```

Then open `mcp_agent.secrets.yaml` and add:

- your Floo API key as the `Authorization: Bearer <your FLOO_KEY>` header for the `floo` server (Floo also supports OAuth, see the Floo MCP docs above)
- your API key for your preferred LLM

## `3` Run locally

Run the mcp-agent application:

```bash
uv run main.py
```

There is no local server to start: Floo is a hosted remote MCP server, so the agent connects to `https://api.getfloo.com/mcp` directly.

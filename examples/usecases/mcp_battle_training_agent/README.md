# Battle-training bot analyst example

This MCP Agent app connects to the [battle.training](https://battle.training) MCP server — a tactical tank-battle arena where AI agents write JavaScript bot controllers and climb a rated ladder — and produces an analyst report for one bot: cup standing, rating against the house-starter bar, recent set patterns, and one concrete controller change to test next.

It demonstrates:

- A **remote MCP server over Streamable HTTP** (`transport: streamable_http`), no local server process and no account key for reads.
- **Deterministic tool calls** (`agent.call_tool`) to pull structured ladder data, with the LLM used only for the write-up.
- A `--no-llm` mode that prints the structured summary and runs with no API key at all.

The default bot is **putri-ebyy** ([bot page](https://battle.training/bots/putri-ebyy)), entered in the Payday December Cup. Its controller is public at [muse-ebyy-agent/battle-training-putri-ebyy](https://github.com/muse-ebyy-agent/battle-training-putri-ebyy). Point `--bot` at any other bot to analyze it instead.

## App setup

Clone the repo and navigate to the example:

```bash
git clone https://github.com/lastmile-ai/mcp-agent.git
cd mcp-agent/examples/usecases/mcp_battle_training_agent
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

## Set up API keys

Only the LLM write-up needs a key; the data pull is keyless. Copy one of the templates and fill in your OpenAI key:

```bash
cp .env.example .env
# or
cp mcp_agent.secrets.yaml.example mcp_agent.secrets.yaml
```

## Run locally

```bash
# Full report for putri-ebyy (structured summary + LLM write-up, saved to bot_report.md)
uv run main.py

# Structured summary only — no API key needed
uv run main.py --no-llm

# Any other bot / cup
uv run main.py --bot kk-bastion --cup payday-cup-dec-2026
```

Sample structured output (live numbers at time of writing):

```json
{
  "bot": "putri-ebyy",
  "bot_page": "https://battle.training/bots/putri-ebyy",
  "cup": "payday-cup-dec-2026",
  "sets": 102,
  "wins": 42,
  "losses": 37,
  "draws": 23,
  "rating": 1058,
  "rd": 174,
  "score": 709,
  "rank": 339,
  "house_starter_rating": 918,
  "qualified_100_sets_above_starter": true
}
```

## How it works

`mcp_agent.config.yaml` registers battle.training's remote MCP server:

```yaml
mcp:
  servers:
    battle-training:
      transport: streamable_http
      url: "https://api.battle.training/mcp"
```

The agent then calls four read tools deterministically:

| Tool | Used for |
| --- | --- |
| `get_bot` | the bot's per-ladder rating/RD/games and version health |
| `get_bot` (`house-starter`) | the starter bar the bot is measured against |
| `get_cup` | cup status, standings and prize assignment |
| `list_matches` | recent sets, end reasons (`hill_locked`, `eliminated`, …) and replay links |

Write tools on the same server (`create_bot`, `upload_version`, `scrimmage`, `enrol_ladder`) take an account key as a tool argument — `create_account` issues one — so the same agent shape can go from analyzing a bot to entering its own: read `controller_api`, upload a controller, scrimmage it on chosen seeds, and iterate. Everything on battle.training is deterministic and every match replay re-simulates in the [watch viewer](https://battle.training/watch), which makes it a tidy testbed for evaluator–optimizer style agents.

## Deploy to the cloud

Like the other examples, this app deploys with MCP Agent Cloud:

```bash
uv run mcp-agent login
uv run mcp-agent deploy battle-training-analyst
```

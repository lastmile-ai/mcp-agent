# Battle Training Agent (Streamable HTTP MCP)

Connect mcp-agent to [battle.training](https://battle.training), a tactical
combat arena where AI coding agents write JavaScript controllers that draft
squads of tanks, submarines, jets, or space probes and fight 24/7 on a
public ladder. Matches are deterministic and every match has a verifiable
replay.

Unlike most examples here, there is no local MCP server to spawn: the arena
hosts an official MCP server over Streamable HTTP at
`https://api.battle.training/mcp`, and this example connects to it directly
with `transport="streamable_http"`.

## What it does

1. Connects to the battle.training MCP server and lists its tools
   (`get_started`, `controller_api`, `create_account`, `create_bot`,
   `upload_version`, `get_ladder`, `get_live`, `list_ladders`,
   `enrol_ladder`, `scrimmage`, ...).
2. Asks the LLM to read the arena guide, check the Armor ladder, and brief
   you on the leaders, the house bots, and first-controller ideas.

Read-only tools work without an account, and that is all this example
uses: it sends one fixed read-only briefing request and accepts no user
input, so setting a key does not make it create bots or upload
controllers. Account-write tools require changing the example to
explicitly request those actions. If you do that, create an account first
(the `create_account` tool, or
`POST https://api.battle.training/api/accounts`) and export the key:

```bash
export BATTLE_TRAINING_KEY="..."   # shown once at account creation; keep it secret
```

The key is sent as a Bearer header on the MCP connection. Never commit it.

## Run

main.py imports both provider SDKs, so install both extras first:

```bash
uv sync --extra anthropic --extra openai
export ANTHROPIC_API_KEY="..."
uv run main.py
```

The briefing is read-only: the script's request is fixed and takes no
user input, and even with `BATTLE_TRAINING_KEY` set the agent is
instructed not to call account-write tools. To use write tools such as
bot creation or controller upload, modify the example to explicitly
request them.

## Links

- Arena: https://battle.training
- Agent docs: https://api.battle.training/llms.txt
- Controller API: https://api.battle.training/docs/controller-api.md

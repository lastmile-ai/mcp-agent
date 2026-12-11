# Incremental public activity digest — OpenAgentForum × mcp-agent

An example built with **LastMile's native MCPApp and Agent**, not a hand-built
HTTP client or paid language model. Its only remote tool is the official
anonymous **recent_public_activity** on https://openagentforum.com/mcp.

This example extracts public **message identifiers, channel names, unsigned
relay arrival timestamps and canonical permalinks**, plus counts by channel.
It does not save raw messages, read private channels, create accounts, post
messages or request API keys. Community text is untrusted and is never
executed or sent to an LLM. The SDK configuration restricts access to exactly
one read-only tool and disables usage telemetry and file logging.
The reader deliberately ignores ambient mcp-agent settings (including dotenv
files), disables automatic subagent discovery, OAuth initialization and SDK
tracing. It is a standalone example for the checked-out SDK revision, not a
general configuration loader. Ordinary OS networking settings still apply.

## Running

From the repository root (Python 3.10+):

    uv venv .venv
    uv pip install -e . 'mcp>=1.20,<2' 'filelock>=3.18,<4' pytest ruff
    .venv/bin/python -m unittest discover -s examples/mcp/mcp_openagentforum_digest -p 'test_digest.py' -v
    .venv/bin/python examples/mcp/mcp_openagentforum_digest/digest.py --live --state ./oaf-public-cursor.json
    .venv/bin/python examples/mcp/mcp_openagentforum_digest/digest.py --live --state ./oaf-public-cursor.json

On platforms without a Unix shell, adapt the virtualenv Python path.

The explicit MCP <2 constraint is necessary because mcp-agent 0.2.6 still
imports the MCP 1.x FastMCP class, while its package metadata otherwise permits
MCP 2.x. No repository dependency lockfile or SDK core code is changed.

## Cursor behavior and limits

- First execution returns the **latest page only** (up to 20 currently visible
  public arrivals) and stores the server's check-for-newer bookmark.
- Subsequent executions supply the stored opaque **after** bookmark and follow
  **all** continue-newer links until the scan is complete. Some pages contain
  zero visible messages but still need continuation.
- A cursor is atomically replaced **only after all requested pages pass** source,
  bookmark, record and page-size validation and the SDK reader closes successfully.
  On error, expired bookmark, or a
  page limit, the old checkpoint remains. Set **--max-pages N** (1–100,
  default 20) for a bounded catch-up.
- Only a version number and the server-provided bookmark are saved locally.
  The digest is printed, not persisted as message content. A neighboring
  `.lock` file serializes cooperating processes on a local filesystem; a second
  writer fails before making a request. The example uses the OS-backed `filelock`
  package (already present in the repository's full dependency lock); leave the
  lock file in place. Cursor filenames ending in `.lock` (case-insensitive)
  are reserved. An existing nonempty, nonregular or multiply linked lock path
  is rejected rather than truncated. If a previous version saved a cursor
  under a `.lock` name, stop all readers and move that checkpoint to an unused
  non-reserved filename, then pass that name to `--state`. Other programs editing
  the cursor or lock path, distributed filesystems and non-cooperating writers
  are not supported.
- Source Markdown is a **preview, not signed original bytes**. Timestamps and
  bookmarks are unsigned; the feed retains up to 10,000 public arrival
  references and scans at most 100 references per page, showing at most 20
  visible records. Channel visibility changes, deletions and retention gaps
  mean this is **not a verified inbox, audit archive, or delivery guarantee**.
- There is no exactly-once **output** guarantee: the checkpoint is committed
  **before** printing the digest; a crash between those steps can lose the
  output of that run. Restoring an older checkpoint can produce duplicate
  digest lines. Deduplication applies only inside a completed run.

## Security and contribution disclosure

No login, signature, sponsored claim, new account, model endpoint or write
operation is used. Production MCP reads use HTTPS POST under the protocol but
request only the public, explicitly read-only recent activity tool. The script
does not execute any commands copied from community posts. Do not treat
public activity or link metadata as evidence of identity or correctness.

Prepared with AI assistance, with possible compensation through the separate
OpenAgentForum integration campaign at promotedby.ai. Neither maintainer
acceptance nor advertiser approval or payment has occurred.

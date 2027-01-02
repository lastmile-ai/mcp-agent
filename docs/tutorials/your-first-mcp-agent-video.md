# Video production kit — "Your first MCP agent in 20 minutes"

Companion production documents for the tutorial at
[`your-first-mcp-agent.mdx`](./your-first-mcp-agent.mdx) and the runnable
example at [`examples/basic/first_mcp_agent/`](../../examples/basic/first_mcp_agent).

Target length: **4:30** (spec allows 3–5 min). Format: screen-recorded
walkthrough with voiceover, beginner's-eye view, including the two
real installation traps the author hit on a genuine first run.

> **Status of the video file:** this kit contains the full script, storyboard
> and shot list. The MP4 itself is recorded and rendered by the contributor
> (identity/recording steps) following this script — see "Recording
> checklist" at the end.

---

## 1. Video script (voiceover, verbatim)

### Scene 1 — Hook (0:00–0:25)

> "This is my first MCP agent, and it took twenty minutes to build — today
> I'll show you how, from a completely empty folder. No MCP experience
> needed. By the end, you'll have a Python agent that fetches a web page,
> reads a local file, and combines both into one answer. And I'll show you
> the two installation traps that ate my first hour, so you skip them."

On screen: empty terminal → `python main.py` producing the final answer
(teaser, sped up) → title card.

### Scene 2 — Project + install (0:25–1:05)

> "Step one: a folder and a virtual environment — `uv venv`, activate it.
> Step two: install mcp-agent. Here's the trap: mcp-agent 0.2.6 doesn't cap
> its dependencies, so a plain install today also pulls mcp 2.x — and
> mcp-agent breaks on it with a 'no module named mcp.server.fastmcp' error.
> The fix is one pin: install mcp-agent with 'mcp less than 2' alongside
> it. Using Anthropic? You need a second pin, 'anthropic less than 2', or
> you'll hit a typing error instead. Both errors and their fixes are in the
> tutorial's troubleshooting table."

On screen: typed commands; brief cutaway showing the real error message,
then the pinned install succeeding.

### Scene 3 — Config + API key (1:05–1:40)

> "mcp-agent reads two files from your project folder. The config file
> declares your MCP servers — here, one 'fetch' server that can download
> web pages — and your model. The secrets file holds your API key, and it
> goes in .gitignore so you never commit it. Config is settings, secrets
> is keys. That separation is deliberate: you can share the config, keep
> the key private."

On screen: the two YAML files being created (pre-typed, cursor jumps to
key lines), `.gitignore` line.

### Scene 4 — Run it, read the output (1:40–2:40)

> "Now the agent itself — forty lines, and I'll walk through what matters.
> An Agent gets a name, an instruction — that's its system prompt — and a
> list of MCP servers it's allowed to use. Here: just fetch. We attach an
> LLM, send one prompt, and the agent loop takes over: the model plans,
> calls the tool, reads the result, answers.
>
> Run it. Watch for four moments. One: 'Up and running with a persistent
> connection' — that's the fetch server starting as a subprocess; your
> agent just gained a tool. Two: the 'Calling Tool' block — the model
> chose the tool and its arguments by itself. Three: the HTTP request
> lines — the real web fetch happening inside the server. Four: 'Agent
> response' — the final answer, composed from the page. Then a clean
> shutdown. Every line of this output is explained in the tutorial."

On screen: main.py with the four log moments highlighted in sequence
(actual run, real timestamps). Pause on the `Calling Tool` JSON block.

### Scene 5 — Add a second tool (2:40–3:30)

> "Here's the whole mental model of mcp-agent: servers publish tools,
> agents are granted servers, and the LLM decides which tools to call.
> For this example, I create a sample file, add
> a filesystem server to the config, list both servers in the agent, and
> allow access only to the sample-files directory. My API keys stay outside it.
> Run again: two tool calls — read the local file, fetch the web page —
> and one combined answer. Same loop, more tools."

On screen: config diff, code diff, run showing BOTH `Calling Tool` blocks
(filesystem then fetch) and the combined answer.

### Scene 6 — Where beginners get stuck (3:30–4:10)

> "Quick recap of the traps, because every one of them cost me time on a
> first run: mcp 2.x without a pin — instant ModuleNotFoundError. Anthropic
> SDK 2.x without a pin — a confusing typing error deep in the framework.
> A 401 — usually the secrets file wasn't loaded because you ran from the
> wrong directory. 'Command not found' for uvx or npx — install uv and
> Node, and be patient with the first download. And the filesystem server
> seeing no files — you have to grant it the directory. All five, with
> exact error text and fixes, are in the troubleshooting table of the
> tutorial."

On screen: split-screen table (error | fix), highlighting rows one by one.

### Scene 7 — Close (4:10–4:30)

> "Twenty minutes, one agent, two tools, and zero MCP experience required.
> The tutorial walks through every line; the example project is in the repo
> under examples/basic/first_mcp_agent. From there, the docs show routers,
> planners and parallel agents — but they're all the same loop you just
> built. See you in the next one."

On screen: final running agent → title card with links
(docs.mcp-agent.com/tutorials/your-first-mcp-agent, repo path).

---

## 2. Storyboard

| Scene | Time | Visual | Narration beat | On-screen text / graphics |
| --- | --- | --- | --- | --- |
| 1 | 0:00–0:25 | Cold open: empty terminal; fast-forward run producing the answer; title card | Hook + promise (20 min, no experience) | Title: "Your first MCP agent in 20 minutes"; small "mcp-agent 0.2.6 · Python" chip |
| 2 | 0:25–1:05 | Screen recording: `uv venv`, installs; cutaway of the real `ModuleNotFoundError` traceback; pinned install | The mcp<2 / anthropic<2 trap | Error message inset (real screenshot); pin commands highlighted |
| 3 | 1:05–1:40 | Screen recording: creating both YAML files; cursor jumps to `mcp.servers`, `api_key`, `.gitignore` | Config vs secrets separation | Labels: "settings" on config, "keys" on secrets |
| 4 | 1:40–2:40 | Screen recording of `main.py` (4 key lines highlighted), then the real run; slow-down + zoom on the four log moments | The agent loop; read the output | Numbered callouts 1–4 matching narration; session_id blurred |
| 5 | 2:40–3:30 | Screen recording: config diff, code diff, run with two `Calling Tool` blocks | Mental model: servers publish, agents are granted, LLM decides | Diagram overlay: Agent → [fetch server, filesystem server] → tools; "granted directory" arrow |
| 6 | 3:30–4:10 | Static table render (error \| fix), rows highlight in sync with VO | Five beginner errors recap | Table = the tutorial's troubleshooting table, restyled |
| 7 | 4:10–4:30 | Final successful run; end card | Recap + next steps | End card: tutorial URL, example path, repo logo |

---

## 3. Shot list

Capture everything at ≥1440p (terminal readable when downscaled to 1080p).
Terminal: dark theme, font ≥ 16pt, 100–120 column width, no personal paths
visible (use a project dir like `~/dev/first_mcp_agent`). Blur the API key
and session ids.

| Shot | Scene | Content | Duration | Notes |
| --- | --- | --- | --- | --- |
| S01 | 1 | Empty terminal, then a pre-recorded sped-up successful run | 12 s | Teaser; run once for real beforehand so the answer text is genuine |
| S02 | 1 | Title card (static graphic) | 8 s | Template: title + subtitle + "no experience needed" |
| S03 | 2 | `mkdir` / `uv venv` / activate typed live | 10 s | Real typing; skip nothing |
| S04 | 2 | Unpinned install failing: real traceback of `ModuleNotFoundError` | 12 s | Reproduce once; keep the exact text |
| S05 | 2 | Pinned install commands + success output | 12 s | Highlight `==0.2.6` and `"mcp<2"` |
| S06 | 2 | Anthropic pin note (static card) | 6 s | Card: `uv pip install "mcp-agent[anthropic]==0.2.6" "mcp<2" "anthropic<2"` |
| S07 | 3 | `mcp_agent.config.yaml` being written | 14 s | Pre-typed text; cursor-jump to `fetch:` and `default_model` |
| S08 | 3 | `mcp_agent.secrets.yaml` + `.gitignore` | 12 s | Zoom on `api_key` line; key value blurred |
| S09 | 4 | `main.py` overview scroll | 12 s | Highlight Agent(...) and generate_str blocks |
| S10 | 4 | `python main.py` full run (real, unedited pace) | 30 s | Four zoom/punch-in moments per storyboard Scene 4 |
| S11 | 5 | `sample-files/hello.txt` creation + config diff | 14 s | Diff view or side-by-side |
| S12 | 5 | Show the Path import, sample directory, context and server arguments | 10 s | Highlight both server names and the new prompt with the absolute file path |
| S13 | 5 | Second run showing both tool calls + combined answer | 24 s | Zoom on each `Calling Tool` block |
| S14 | 6 | Troubleshooting table (static render from the tutorial) | 34 s | Row-by-row highlight synced to VO |
| S15 | 7 | Final successful run (reuse S10 tail or new short run) | 12 s | |
| S16 | 7 | End card (static graphic) | 8 s | URLs: docs tutorial, examples path |

Total ≈ 4:30 excluding transitions.

---

## 4. Recording checklist (before filming)

- [ ] Fresh machine or clean venv; run the **exact** commands from the tutorial once end-to-end (this is also the "tested before submission" evidence for the PR).
- [ ] Reproduce error #1 (`mcp<2` trap) and error #2 (`anthropic<2` trap) once each; save the real tracebacks for S04.
- [ ] Prepare `sample-files/hello.txt` and the second-tool config/code diffs (S11–S13) so the run shows two tool calls.
- [ ] Verify the model answers deterministically enough for capture (re-run until the fetch + summarize flow succeeds; keep that run's log).
- [ ] Terminal set to dark theme, large font; hide personal paths; blur key/session ids in post.
- [ ] Record voiceover separately if possible; sync in post.
- [ ] Export 1080p MP4 (H.264), name it per the repo convention once the maintainers confirm where videos live.
- [ ] Publish per maintainer guidance (repo docs, mcp-agent YouTube, or both) and link it from the tutorial page if requested.

## 5. Title / thumbnail suggestions (for the human recorder)

- Title: "Your First MCP Agent in 20 Minutes (Python, No Experience Needed)"
- Thumbnail: terminal showing the agent's answer + big "20:00" countdown motif; face-cam optional for the "genuine first run" angle.

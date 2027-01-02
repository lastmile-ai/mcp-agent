# First MCP Agent

A guided 20-minute beginner tutorial and its runnable companion example:
build one Python agent with a single MCP server (fetch), run it, read the
output line by line, then give it a second tool (filesystem).

The full walkthrough — including the expected output explained line by
line and a troubleshooting table for the five errors beginners hit most —
lives in the docs:

- Tutorial: [docs.mcp-agent.com → Tutorials → Your first MCP agent in 20 minutes](https://docs.mcp-agent.com/tutorials/your-first-mcp-agent)
- Video script & storyboard (for the companion walkthrough video): `docs/tutorials/your-first-mcp-agent-video.md`

## Run it

```bash
cd examples/basic/first_mcp_agent
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt   # pinned; see the note inside
cp mcp_agent.secrets.yaml.example mcp_agent.secrets.yaml
# edit mcp_agent.secrets.yaml and put your API key in it
python main.py
```

`sample-files/hello.txt` is used by the tutorial's "add a second tool" step, where the
filesystem MCP server gets access only to `sample-files`. Keep your keys in the parent directory.

# Health Vietnam MCP Agent (Streamable HTTP)

Connect `mcp-agent` to [Health Vietnam](https://github.com/healthvietnam/healthvietnam.com), an open-access medical knowledge base (CC BY 4.0) with 5 installable `SKILL.md` skills, 16 core WHO Asia-Pacific clinical calculators (41 web tools), a 15-language directory, and a zero-auth Streamable HTTP MCP endpoint at `https://healthvietnam.com/mcp`.

Because the server runs remotely over Streamable HTTP with zero authentication, no local MCP server process or API key is required to inspect and call its 12 read-only tools.

## Available Tools

- `search_medical_guides`, `get_medical_knowledge_graph`, `search_medical_hubs`, `list_health_topics`
- `recommend_clinical_tools`, `calculate_health_metric`, `get_clinical_methodology`, `get_health_quiz_methodology`
- `calculate_vn_salary_benefits`, `search_medical_directory`, `search_healthcare_jobs`, `get_career_knowledge_graph`

## Setup

```bash
cd examples/usecases/mcp_health_vietnam
uv sync
```

## Run without an LLM API key (`--tools-only`)

List live tools and invoke a deterministic WHO Asia-Pacific BMI check (`calculate_health_metric`):

```bash
uv run main.py --tools-only
```

## Run with an LLM agent

```bash
cp mcp_agent.secrets.yaml.example mcp_agent.secrets.yaml
# Add your OpenAI API key to mcp_agent.secrets.yaml
uv run main.py
```

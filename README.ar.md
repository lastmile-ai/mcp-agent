<p align="center">
  <a href="https://docs.mcp-agent.com"><img src="https://github.com/user-attachments/assets/c8d059e5-bd56-4ea2-a72d-807fb4897bde" alt="Logo" width="300" /></a>
</p>

<p align="center">
  <em>ابنِ وكلاء فعّالين باستخدام بروتوكول سياق النموذج (Model Context Protocol) عبر أنماط بسيطة وقابلة للتركيب.</em>

<p align="center">
  <a href="README.md">English</a> | <strong>العربية</strong>
</p>

<p align="center">
  <a href="https://github.com/lastmile-ai/mcp-agent/tree/main/examples" target="_blank"><strong>الأمثلة</strong></a>
  |
  <a href="https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/overview" target="_blank"><strong>بناء وكلاء فعّالين</strong></a>
  |
  <a href="https://modelcontextprotocol.io/introduction" target="_blank"><strong>MCP</strong></a>
</p>

<p align="center">
<a href="https://docs.mcp-agent.com"><img src="https://img.shields.io/badge/docs-8F?style=flat&link=https%3A%2F%2Fdocs.mcp-agent.com%2F" /><a/>
<a href="https://pypi.org/project/mcp-agent/"><img src="https://img.shields.io/pypi/v/mcp-agent?color=%2334D058&label=pypi" /></a>
<img alt="Pepy Total Downloads" src="https://img.shields.io/pepy/dt/mcp-agent?label=pypi%20%7C%20downloads"/>
<a href="https://github.com/lastmile-ai/mcp-agent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg"/></a>
<a href="https://lmai.link/discord/mcp-agent"><img src="https://img.shields.io/badge/Discord-%235865F2.svg?logo=discord&logoColor=white" alt="discord"/></a>
</p>

<p align="center">
<a href="https://trendshift.io/repositories/13216" target="_blank"><img src="https://trendshift.io/api/badge/repositories/13216" alt="lastmile-ai%2Fmcp-agent | Trendshift" style="width: 250px; height: 55px;" width="250" height="55"/></a>
</p>

<a id="overview"></a>
## نظرة عامة

**`mcp-agent`** إطار عمل بسيط وقابل للتركيب لبناء وكلاء فعّالين باستخدام [بروتوكول سياق النموذج (Model Context Protocol)](https://modelcontextprotocol.io/introduction).

> [!Note]
> رؤية mcp-agent هي أن _بروتوكول MCP هو كل ما تحتاجه لبناء الوكلاء، وأن الأنماط البسيطة أكثر متانة من المعماريات المعقّدة عند تسليم وكلاء عاليي الجودة_.

يمنحك `mcp-agent` ما يلي:

1. **دعم كامل لـ MCP**: ينفّذ بروتوكول MCP _بالكامل_، ويتولّى إدارة دورة حياة اتصالات خوادم MCP نيابةً عنك.
2. **أنماط وكلاء فعّالة**: ينفّذ كل نمط ورد في [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) من Anthropic بطريقة _قابلة للتركيب_، مما يتيح لك ربط هذه الأنماط ببعضها.
3. **وكلاء متينون (Durable)**: يعمل للوكلاء البسيطين ويتوسّع لتدفقات عمل متقدّمة مبنية على [Temporal](https://temporal.io/) بحيث يمكنك الإيقاف المؤقت والاستئناف والتعافي دون أي تغيير في واجهة برمجة تطبيقات وكيلك.

<u>باختصار، هذه أبسط وأسهل طريقة لبناء تطبيقات وكلاء متينة</u>.

نرحّب بجميع أنواع [المساهمات](/CONTRIBUTING.md) والملاحظات ومساعدتك في تحسين هذا المشروع.

<a id="minimal-example"></a>
**مثال مختصر**

```python
import asyncio

from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

app = MCPApp(name="hello_world")

async def main():
    async with app.run():
        agent = Agent(
            name="finder",
            instruction="Use filesystem and fetch to answer questions.",
            server_names=["filesystem", "fetch"],
        )
        async with agent:
            llm = await agent.attach_llm(OpenAIAugmentedLLM)
            answer = await llm.generate_str("Summarize README.md in two sentences.")
            print(answer)


if __name__ == "__main__":
    asyncio.run(main())

# Add your LLM API key to `mcp_agent.secrets.yaml` or set it in env.
# The [Getting Started guide](https://docs.mcp-agent.com/get-started/overview) walks through configuration and secrets in detail.

```

## لمحة سريعة

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>ابنِ وكيلاً</h3>
      <p>اربط نماذج اللغة الكبيرة بخوادم MCP عبر أنماط بسيطة وقابلة للتركيب مثل map-reduce والمُنسِّق (orchestrator) والمقيّم-المحسِّن (evaluator-optimizer) والموجّه (router) وغيرها.</p>
      <p>
        <a href="https://docs.mcp-agent.com/get-started/overview">البدء السريع ↗</a> | 
        <a href="https://docs.mcp-agent.com/mcp-agent-sdk/overview">التوثيق ↗</a>
      </p>
    </td>
    <td width="50%" valign="top">
      <h3>أنشئ أي نوع من خوادم MCP</h3>
      <p>أنشئ خوادم MCP بواجهة برمجة متوافقة مع FastMCP. يمكنك حتى كشف الوكلاء كخوادم MCP.</p>
      <p>
        <a href="https://docs.mcp-agent.com/mcp-agent-sdk/mcp/agent-as-mcp-server">خادم MCP Agent ↗</a> | 
        <a href="https://docs.mcp-agent.com/cloud/use-cases/deploy-chatgpt-apps">🎨 ابنِ تطبيق ChatGPT ↗</a> | 
        <a href="https://github.com/lastmile-ai/mcp-agent/tree/main/examples/mcp_agent_server">الأمثلة ↗</a>
      </p>
    </td>
  </tr>
    <tr>
    <td width="50%" valign="top">
      <h3>دعم كامل لـ MCP</h3>
      <p><b>الأساسيات:</b> الأدوات ✅ الموارد ✅ التلميحات (Prompts) ✅ الإشعارات ✅<br/>
      <b>المتقدّم:</b> OAuth ✅ المعاينة (Sampling) ✅ الاستقصاء (Elicitation) ✅ الجذور (Roots) ✅</p>
      <p>
        <a href="https://github.com/lastmile-ai/mcp-agent/tree/main/examples/mcp">الأمثلة ↗</a> | 
        <a href="https://modelcontextprotocol.io/docs/getting-started/intro">توثيق MCP ↗</a>
      </p>
    </td>
    <td width="50%" valign="top">
      <h3>تنفيذ متين (Temporal)</h3>
      <p>يتوسّع لأحمال الإنتاج باستخدام Temporal كخلفية تشغيل للوكلاء <i>دون أي تغيير في واجهة برمجة التطبيقات</i>.</p>
      <p>
        <a href="https://docs.mcp-agent.com/mcp-agent-sdk/advanced/durable-agents">التوثيق ↗</a> | 
        <a href="https://github.com/lastmile-ai/mcp-agent/tree/main/examples/temporal">الأمثلة ↗</a>
      </p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>☁️ انشر إلى السحابة</h3>
      <p><b>تجريبي:</b> انشر الوكلاء بنفسك، أو استخدم <b>mcp-c</b> لبيئة تشغيل وكلاء مُدارة. تُنشر جميع التطبيقات كخوادم MCP.</p>
      <p>
        <a href="https://www.youtube.com/watch?v=0C4VY-3IVNU">عرض توضيحي ↗</a> |
        <a href="https://docs.mcp-agent.com/get-started/cloud">البدء السريع للسحابة ↗</a> | 
        <a href="https://github.com/lastmile-ai/mcp-agent/tree/main/examples/cloud">الأمثلة ↗</a>
      </p>
    </td>
  </tr>
</table>

## التوثيق والبناء باستخدام نماذج اللغة الكبيرة

يتوفّر توثيق mcp-agent الكامل على **[docs.mcp-agent.com](https://docs.mcp-agent.com)**، ويشمل أدلة SDK الكاملة ومرجع واجهة سطر الأوامر (CLI) والأنماط المتقدّمة. يقدّم هذا الملف نظرة عامة عالية المستوى لتبدأ العمل.

- [`llms-full.txt`](https://docs.mcp-agent.com/llms-full.txt): يحتوي على التوثيق كاملاً.
- [`llms.txt`](https://docs.mcp-agent.com/llms.txt): خريطة موقع تسرد الصفحات الرئيسية في التوثيق.
- [خادم MCP للتوثيق](https://docs.mcp-agent.com/mcp)

## جدول المحتويات

- [نظرة عامة](#overview)
- [مثال مختصر](#minimal-example)
- [البدء السريع](#get-started)
- [لماذا mcp-agent](#why-use-mcp-agent)
- [المكوّنات الأساسية](#core-components)
  - [MCPApp](#mcpapp)
  - [الوكلاء وAgentSpec](#agents--agentspec)
  - [Augmented LLM](#augmented-llm)
  - [تدفقات العمل والمزخرفات (decorators)](#workflows--decorators)
  - [الإعداد والأسرار](#configuration--secrets)
  - [تكامل MCP](#mcp-integration)
- [أنماط تدفقات العمل](#workflow-patterns)
- [مرجع واجهة سطر الأوامر (CLI)](#cli-reference)
- [المصادقة](#authentication)
- [متقدّم](#advanced)
  - [المراقبة وأدوات التحكّم](#observability--controls)
  - [تركيب تدفقات العمل](#composing-workflows)
  - [التنفيذ المتين](#durable-execution)
  - [خوادم الوكلاء](#agent-servers)
  - [الإشارات وإدخال الإنسان](#signals--human-input)
  - [إعداد التطبيق](#app-configuration)
  - [الأيقونات](#icons)
  - [إدارة خوادم MCP](#mcp-server-management)
- [النشر إلى السحابة](#cloud-deployment)
- [الأمثلة](#examples)
- [الأسئلة الشائعة](#faqs)
- [المجتمع والمساهمات](#contributing)

<a id="get-started"></a>
## البدء

> [!TIP]
> واجهة سطر الأوامر متاحة عبر `uvx mcp-agent`.
> للبدء بسرعة،
> أنشئ مشروعاً هيكلياً باستخدام `uvx mcp-agent init` ثم انشر باستخدام `uvx mcp-agent deploy my-agent`.
>
> يمكنك البدء خلال دقيقتين بتنفيذ هذه الأوامر:
>
> ```bash
> mkdir hello-mcp-agent && cd hello-mcp-agent
> uvx mcp-agent init
> uv init
> uv add "mcp-agent[openai]"
> # Add openai API key to `mcp_agent.secrets.yaml` or set `OPENAI_API_KEY`
> uv run main.py
> ```

### التثبيت

نوصي باستخدام [uv](https://docs.astral.sh/uv/) لإدارة مشاريع Python (`uv init`).

```bash
uv add "mcp-agent"
```

أو بدلاً من ذلك:

```bash
pip install mcp-agent
```

أضف أيضاً الحزم الاختيارية لمزوّدي نماذج اللغة (مثل `uv add "mcp-agent[openai, anthropic, google, azure, bedrock]"`).

### البدء السريع

> [!TIP]
> يحتوي مجلد [`examples`](/examples) على عدة تطبيقات مثال للبدء بها.
> لتشغيل مثال، استنسخ هذا المستودع (أو أنشئ مثالاً باستخدام `uvx mcp-agent init --template basic --dir my-first-agent`)
>
> ```bash
> cd examples/basic/mcp_basic_agent # Or any other example
> # Option A: secrets YAML
> # cp mcp_agent.secrets.yaml.example mcp_agent.secrets.yaml && edit mcp_agent.secrets.yaml
> uv run main.py
> ```

هذا وكيل "finder" أساسي يستخدم خادمي fetch وfilesystem للبحث عن ملف وقراءة مدوّنة وكتابة تغريدة. [رابط المثال](./examples/basic/mcp_basic_agent/):

<details open>
<summary>finder_agent.py</summary>

```python
import asyncio
import os

from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

app = MCPApp(name="hello_world_agent")

async def example_usage():
    async with app.run() as mcp_agent_app:
        logger = mcp_agent_app.logger
        # This agent can read the filesystem or fetch URLs
        finder_agent = Agent(
            name="finder",
            instruction="""You can read local files or fetch URLs.
                Return the requested information when asked.""",
            server_names=["fetch", "filesystem"], # MCP servers this Agent can use
        )

        async with finder_agent:
            # Automatically initializes the MCP servers and adds their tools for LLM use
            tools = await finder_agent.list_tools()
            logger.info(f"Tools available:", data=tools)

            # Attach an OpenAI LLM to the agent (defaults to GPT-4o)
            llm = await finder_agent.attach_llm(OpenAIAugmentedLLM)

            # This will perform a file lookup and read using the filesystem server
            result = await llm.generate_str(
                message="Show me what's in README.md verbatim"
            )
            logger.info(f"README.md contents: {result}")

            # Uses the fetch server to fetch the content from URL
            result = await llm.generate_str(
                message="Print the first two paragraphs from https://www.anthropic.com/research/building-effective-agents"
            )
            logger.info(f"Blog intro: {result}")

            # Multi-turn interactions by default
            result = await llm.generate_str("Summarize that in a 128-char tweet")
            logger.info(f"Tweet: {result}")

if __name__ == "__main__":
    asyncio.run(example_usage())

```

</details>

<details>
<summary>mcp_agent.config.yaml</summary>

```yaml
execution_engine: asyncio
logger:
  transports: [console] # You can use [file, console] for both
  level: debug
  path: "logs/mcp-agent.jsonl" # Used for file transport
  # For dynamic log filenames:
  # path_settings:
  #   path_pattern: "logs/mcp-agent-{unique_id}.jsonl"
  #   unique_id: "timestamp"  # Or "session_id"
  #   timestamp_format: "%Y%m%d_%H%M%S"

mcp:
  servers:
    fetch:
      command: "uvx"
      args: ["mcp-server-fetch"]
    filesystem:
      command: "npx"
      args:
        [
          "-y",
          "@modelcontextprotocol/server-filesystem",
          "<add_your_directories>",
        ]

openai:
  # Secrets (API keys, etc.) are stored in an mcp_agent.secrets.yaml file which can be gitignored
  default_model: gpt-4o
```

</details>

<details>
<summary>مخرجات الوكيل</summary>
<img width="2398" alt="Image" src="https://github.com/user-attachments/assets/eaa60fdf-bcc6-460b-926e-6fa8534e9089" />
</details>

<a id="why-use-mcp-agent"></a>
## لماذا تستخدم `mcp-agent`؟

هناك أطر عمل كثيرة للذكاء الاصطناعي بالفعل. لكن `mcp-agent` هو الإطار الوحيد المصمّم خصيصاً لبروتوكول مشترك — [MCP](https://modelcontextprotocol.io/introduction). يزاوج [mcp-agent](https://docs.mcp-agent.com/get-started/welcome) بين أنماط Building Effective Agents من Anthropic وبيئة تشغيل MCP متكاملة المزايا، لتتمكّن من التركيز على السلوك بدلاً من النماذج المتكرّرة. تختاره الفرق لأنه:

- **قابل للتركيب** – كل نمط يُقدَّم كتدفّق عمل قابل لإعادة الاستخدام يمكنك مزجه ومطابقته.
- **أصيل لـ MCP** – أي خادم MCP (filesystem وfetch وSlack وJira وتطبيقات FastMCP) يتصل دون محوّلات مخصّصة.
- **جاهز للإنتاج** – المتانة المدعومة بـ Temporal والسجلات المنظّمة ومحاسبة الرموز (token accounting) والنشر السحابي كلها مزايا أساسية.
- **Pythonي** – حفنة من المزخرفات ومديري السياق تربط كل شيء معاً.

التوثيق: [مرحباً بك في mcp-agent](https://docs.mcp-agent.com/get-started/welcome) • [نظرة عامة على الأنماط الفعّالة](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/overview).

<a id="core-components"></a>
## المكوّنات الأساسية

يدور كل مشروع حول بيئة تشغيل واحدة `MCPApp` تحمّل الإعداد وتسجّل الوكلاء وخوادم MCP وتكشف الأدوات وتدفقات العمل. يستعرض [دليل المكوّنات الأساسية](https://docs.mcp-agent.com/mcp-agent-sdk/overview) هذه اللبنات.

<a id="mcpapp"></a>
### MCPApp

يهيّئ الإعداد والتسجيل والتتبّع ومحرّك التنفيذ بحيث يتشارك كل شيء سياقاً واحداً.

```python
from mcp_agent.app import MCPApp

app = MCPApp(name="finder_app")

async def main():
    async with app.run() as running_app:
        logger = running_app.logger
        logger.info("App ready", data={"servers": list(running_app.context.server_registry.registry)})
```

التوثيق: [MCPApp](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/mcpapp) • مثال: [`examples/basic/mcp_basic_agent`](./examples/basic/mcp_basic_agent/).

<a id="agents--agentspec"></a>
### الوكلاء وAgentSpec

يربط الوكلاء التعليمات بخوادم MCP (والدوال الاختيارية) التي يجوز لهم استدعاؤها. يمكن تحميل تعريفات `AgentSpec` من القرص وتحويلها إلى وكلاء أو Augmented LLMs عبر دوال المصنع المساعدة.

```python
from pathlib import Path
from mcp_agent.agents.agent import Agent
from mcp_agent.workflows.factory import load_agent_specs_from_file

agent = Agent(
    name="researcher",
    instruction="Research topics using web and filesystem access",
    server_names=["fetch", "filesystem"],
)

async with agent:
    tools = await agent.list_tools()

async with app.run() as running_app:
    specs = load_agent_specs_from_file(
        str(Path("examples/basic/agent_factory/agents.yaml")),
        context=running_app.context,
    )
```

التوثيق: [الوكلاء](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/agents) • [دوال مصنع الوكلاء](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/agents#agentspec-and-factory-helpers) • الأمثلة: [`examples/basic/agent_factory`](./examples/basic/agent_factory/).

<a id="augmented-llm"></a>
### Augmented LLM

تغلّف Augmented LLMs حِزم SDK المزوّدين مع أدوات الوكيل وذاكرته ومساعدات المخرجات المنظّمة. أرفق واحداً بوكيل لتتمكّن من استخدام `generate` و`generate_str` و`generate_structured`.

```python
from pydantic import BaseModel
from mcp_agent.workflows.llm.augmented_llm import RequestParams
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

class Summary(BaseModel):
    title: str
    verdict: str

async with agent:
    llm = await agent.attach_llm(OpenAIAugmentedLLM)
    report = await llm.generate_str(
        message="Draft a 3-sentence release note from CHANGELOG.md",
        request_params=RequestParams(maxTokens=400, temperature=0.2),
    )
    structured = await llm.generate_structured(
        message="Return a JSON object with `title` and `verdict` summarising the README.",
        response_model=Summary,
    )
```

التوثيق: [Augmented LLMs](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/augmented-llm) • الأمثلة: [`examples/basic/mcp_basic_agent`](./examples/basic/mcp_basic_agent/) ومشاريع تدفقات العمل المذكورة في [gallery.md](gallery.md#workflow-patterns).

<a id="workflows--decorators"></a>
### تدفقات العمل والمزخرفات (decorators)

تحوّل مزخرفات `MCPApp` الدوال المتزامنة (coroutines) إلى تدفقات عمل وأدوات متينة. تعمل التعليقات التوضيحية نفسها مع كلٍّ من `asyncio` وTemporal.

```python
from datetime import timedelta
from mcp_agent.executor.workflow import Workflow, WorkflowResult

@app.workflow
class PublishArticle(Workflow[WorkflowResult[str]]):
    @app.workflow_task(schedule_to_close_timeout=timedelta(minutes=5))
    async def draft(self, topic: str) -> str:
        return f"- intro to {topic}\n- highlights\n- next steps"

    @app.workflow_run
    async def run(self, topic: str) -> WorkflowResult[str]:
        outline = await self.draft(topic)
        return WorkflowResult(value=outline)
```


التوثيق: [مرجع المزخرفات](https://docs.mcp-agent.com/reference/decorators) • الأمثلة: [`examples/workflows`](./examples/workflows/).

<a id="configuration--secrets"></a>
### الإعداد والأسرار

تُحمَّل الإعدادات من `mcp_agent.config.yaml` و`mcp_agent.secrets.yaml` ومتغيّرات البيئة وسلاسل التحميل المسبق الاختيارية. أبقِ الأسرار خارج التحكّم في المصدر.

```yaml
# mcp_agent.config.yaml
execution_engine: asyncio
mcp:
  servers:
    fetch:
      command: "uvx"
      args: ["mcp-server-fetch"]
    filesystem:
      command: "npx"
      args: ["-y", "@modelcontextprotocol/server-filesystem"]
openai:
  default_model: gpt-4o-mini

# mcp_agent.secrets.yaml (gitignored)
openai:
  api_key: "${OPENAI_API_KEY}"
```

التوثيق: [مرجع الإعداد](https://docs.mcp-agent.com/reference/configuration) • [تحديد الأسرار](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/specify-secrets).

<a id="mcp-integration"></a>
### تكامل MCP

اتصل بخوادم MCP الموجودة برمجياً أو اجمع عدة خوادم في واجهة واحدة.

```python
from mcp_agent.mcp.gen_client import gen_client

async with app.run():
    async with gen_client("filesystem", app.server_registry, context=app.context) as client:
        resources = await client.list_resources()
        app.logger.info("Filesystem resources", data={"uris": [r.uri for r in resources.resources]})
```

التوثيق: [نظرة عامة على تكامل MCP](https://docs.mcp-agent.com/mcp/overview) • الأمثلة: [`examples/mcp`](./examples/mcp/).

<a id="workflow-patterns"></a>
## أنماط تدفقات العمل

تُنفَّذ أنماط الوكلاء الرئيسية بصفتها `AugmentedLLM`. استخدم دوال المصنع المساعدة لربطها أو استعرض المشاريع القابلة للتشغيل المذكورة في [gallery.md](gallery.md#workflow-patterns).

| النمط               | الدالة المساعدة                                                                          | الملخّص                                                                                                                                                                                                                                                                                                                                                                                                                                                            | التوثيق                                                                                                   |
| --------------------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| التفرّع والتجميع (Map-Reduce) | `create_parallel_llm(...)`                                                      | وزّع المهام على متخصّصين ثم اجمع التقارير.<br><a href="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F406bb032ca007fd1624f261af717d70e6ca86286-2401x1000.png&w=3840&q=75"><img src="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F406bb032ca007fd1624f261af717d70e6ca86286-2401x1000.png&w=3840&q=75" width="260"/></a>     | [Parallel](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/map-reduce)                     |
| الموجّه (Router)                | `create_router_llm(...)` / `create_router_embedding(...)`                       | وجّه الطلبات إلى أفضل وكيل أو خادم أو دالة.<br><a href="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F5c0c0e9fe4def0b584c04d37849941da55e5e71c-2401x1000.png&w=3840&q=75"><img src="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F5c0c0e9fe4def0b584c04d37849941da55e5e71c-2401x1000.png&w=3840&q=75" width="260"/></a> | [Router](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/router)                           |
| مصنّف النوايا     | `create_intent_classifier_llm(...)` / `create_intent_classifier_embedding(...)` | صنّف إدخال المستخدم إلى نوايا قبل الأتمتة.                                                                                                                                                                                                                                                                                                                                                                                                                  | [Intent classifier](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/intent-classifier)     |
| المنسّق-العاملون (Orchestrator-workers)  | `create_orchestrator(...)`                                                      | أنشئ خططاً ونسّق بين وكلاء العاملين.<br><a href="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F8985fc683fae4780fb34eab1365ab78c7e51bc8e-2401x1000.png&w=3840&q=75"><img src="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F8985fc683fae4780fb34eab1365ab78c7e51bc8e-2401x1000.png&w=3840&q=75" width="260"/></a>           | [Planner](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/planner)                         |
| البحث العميق         | `create_deep_orchestrator(...)`                                                 | بحث طويل المدى مع استخراج المعرفة وفحوص السياسات.                                                                                                                                                                                                                                                                                                                                                                                                 | [Deep research](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/deep-research)             |
| المقيّم-المحسِّن (Evaluator-optimizer)   | `create_evaluator_optimizer_llm(...)`                                           | كرّر حتى يوافق المقيّم على النتيجة.<br><a href="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F14f51e6406ccb29e695da48b17017e899a6119c7-2401x1000.png&w=3840&q=75"><img src="https://www.anthropic.com/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F14f51e6406ccb29e695da48b17017e899a6119c7-2401x1000.png&w=3840&q=75" width="260"/></a>        | [Evaluator-optimizer](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/evaluator-optimizer) |
| السرب (Swarm)                 | `create_swarm(...)`                                                             | تسليم متبادل بين عدة وكلاء متوافق مع OpenAI Swarm.<br><a href="https://github.com/openai/swarm/blob/main/assets/swarm_diagram.png?raw=true"><img src="https://github.com/openai/swarm/blob/main/assets/swarm_diagram.png?raw=true" width="220"/></a>                                                                                                                                                                                                               | [Swarm](https://docs.mcp-agent.com/mcp-agent-sdk/effective-patterns/swarm)                             |

<a id="durable-execution"></a>
## التنفيذ المتين

بدّل `execution_engine` إلى `temporal` للحصول على الإيقاف المؤقت والاستئناف وإعادة المحاولة وإدخال الإنسان والسجل المتين — دون تغيير كود تدفق العمل. شغّل عاملاً (worker) إلى جانب تطبيقك لاستضافة الأنشطة.

```python
from mcp_agent.executor.temporal import create_temporal_worker_for_app

async with create_temporal_worker_for_app(app) as worker:
    await worker.run()
```

التوثيق: [الوكلاء المتينون](https://docs.mcp-agent.com/mcp-agent-sdk/advanced/durable-agents) • [الخلفية الزمنية (Temporal)](https://docs.mcp-agent.com/advanced/temporal) • الأمثلة: [`examples/temporal`](./examples/temporal/).

<a id="agent-servers"></a>
## خوادم الوكلاء

اكشف `MCPApp` كخادم MCP قياسي بحيث يمكن لـ Claude Desktop أو Cursor أو العملاء المخصّصين استدعاء أدواتك وتدفقات عملك.

```python
from mcp_agent.server import create_mcp_server_for_app

@app.tool
def grade_story(story: str) -> str:
    return "Report..."

if __name__ == "__main__":
    server = create_mcp_server_for_app(app)
    server.run_stdio()
```

التوثيق: [خوادم الوكلاء](https://docs.mcp-agent.com/mcp-agent-sdk/mcp/agent-as-mcp-server) • الأمثلة: [`examples/mcp_agent_server`](./examples/mcp_agent_server/).

<a id="cli-reference"></a>
## مرجع واجهة سطر الأوامر (CLI)

ينشئ `uvx mcp-agent` المشاريع الهيكلية ويدير الأسرار ويستعرض تدفقات العمل وينشر إلى السحابة.

```bash
uvx mcp-agent init --template basic             # Scaffold a new project
uvx mcp-agent deploy my-agent                   # Deploy to mcp-agent Cloud
```

التوثيق: [مرجع واجهة سطر الأوامر (CLI)](https://docs.mcp-agent.com/reference/cli) • [أدلة البدء](https://docs.mcp-agent.com/get-started/quickstart).

<a id="authentication"></a>
## المصادقة

حمّل مفاتيح API من ملفات الأسرار أو استخدم عميل OAuth المدمج لجلب رموز خوادم MCP وتحفظها.

```yaml
# mcp_agent.config.yaml excerpt
oauth:
  providers:
    github:
      client_id: "${GITHUB_CLIENT_ID}"
      client_secret: "${GITHUB_CLIENT_SECRET}"
      scopes: ["repo", "user"]
```

التوثيق: [المصادقة المتقدّمة](https://docs.mcp-agent.com/mcp-agent-sdk/advanced/authentication) • [مصادقة الخادم](https://docs.mcp-agent.com/mcp-agent-sdk/mcp/server-authentication) • الأمثلة: [`examples/basic/oauth_basic_agent`](./examples/basic/oauth_basic_agent/).

<a id="advanced"></a>
## متقدّم

<a id="observability--controls"></a>
### المراقبة وأدوات التحكّم

فعّل السجلات المنظّمة وOpenTelemetry عبر الإعداد، وتتبّع استخدام الرموز برمجياً.

```yaml
# mcp_agent.config.yaml
logger:
  transports: [console]
  level: info
otel:
  enabled: true
  exporters:
    - console
```

يتتبّع `TokenCounter` استخدام الرموز للوكلاء وتدفقات العمل وعُقد نماذج اللغة. أرفق مراقبين (watchers) لبثّ التحديثات أو إطلاق التنبيهات.

```python
# Inside `async with app.run() as running_app:`
# token_counter lives on the running app context when tracing is enabled.
token_counter = running_app.context.token_counter

class TokenMonitor:
    async def on_token_update(self, node, usage):
        print(f"[{node.name}] total={usage.total_tokens}")

monitor = TokenMonitor()
watch_id = await token_counter.watch(
    callback=monitor.on_token_update,
    node_type="llm",
    threshold=1_000,
    include_subtree=True,
)

await token_counter.unwatch(watch_id)
```

التوثيق: [المراقبة](https://docs.mcp-agent.com/mcp-agent-sdk/advanced/observability) • الأمثلة: [`examples/tracing`](./examples/tracing/).

<a id="composing-workflows"></a>
### تركيب تدفقات العمل

امزج AgentSpecs ومطابقها لبناء تدفقات عمل أعلى مستوى باستخدام دوال المصنع المساعدة — الموجّهات وخطوط الأنابيب المتوازية والمنسّقين وغيرها.

```python
from mcp_agent.workflows.factory import create_router_llm

# specs are loaded via load_agent_specs_from_file as shown above.
async with app.run() as running_app:
    router = await create_router_llm(
        agents=specs,
        provider="openai",
        context=running_app.context,
    )
```

التوثيق: [تركيب تدفقات العمل](https://docs.mcp-agent.com/mcp-agent-sdk/advanced/composition) • الأمثلة: [`examples/basic/agent_factory`](./examples/basic/agent_factory/).

<a id="signals--human-input"></a>
### الإشارات وإدخال الإنسان

أوقف تدفقات العمل مؤقتاً للموافقات أو بيانات إضافية. يخزّن Temporal الحالة بشكل متين حتى يستأنف مشغّلٌ التشغيل.

```python
from mcp_agent.human_input.types import HumanInputRequest

response = await self.context.request_human_input(
    HumanInputRequest(
        prompt="Approve the draft?",
        required=True,
        metadata={"workflow_id": self.context.workflow_id},
    )
)
```

استأنف باستخدام `mcp-agent cloud workflows resume … --payload '{"content": "approve"}'`. التوثيق: [نشر الوكلاء – إدخال الإنسان](https://docs.mcp-agent.com/cloud/use-cases/deploy-agents#human-in-the-loop-patterns) • الأمثلة: [`examples/human_input/temporal`](./examples/human_input/temporal/).

<a id="app-configuration"></a>
### إعداد التطبيق

ابنِ كائنات `Settings` برمجياً عندما تحتاج إلى إعداد ديناميكي (الاختبارات والمضيفين متعدّدي المستأجرين) بدلاً من ملفات YAML.

```python
from mcp_agent.config import Settings, MCPSettings, MCPServerSettings

settings = Settings(
    execution_engine="asyncio",
    mcp=MCPSettings(
        servers={
            "fetch": MCPServerSettings(command="uvx", args=["mcp-server-fetch"]),
        }
    ),
)
app = MCPApp(name="configured_app", settings=settings)
```

التوثيق: [إعداد تطبيقك](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/configuring-your-application).

<a id="icons"></a>
### الأيقونات

أضف أيقونات إلى الوكلاء والأدوات بحيث تعرض عملاء MCP الذين يدعمون الصور (Claude Desktop وCursor) واجهات أغنى.

```python
from base64 import standard_b64encode
from pathlib import Path
from mcp_agent.icons import Icon

icon_data = standard_b64encode(Path("my-icon.png").read_bytes()).decode()
icon = Icon(src=f"data:image/png;base64,{icon_data}", mimeType="image/png", sizes=["64x64"])

app = MCPApp(name="my_app_with_icon", icons=[icon])

@app.tool(icons=[icon])
async def my_tool() -> str:
    return "Hello with style"
```

التوثيق: [أيقونات `MCPApp`](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/mcpapp#icons) • الأمثلة: [`examples/mcp_agent_server/asyncio`](./examples/mcp_agent_server/asyncio/).

<a id="mcp-server-management"></a>
### إدارة خوادم MCP

استخدم `MCPAggregator` أو `gen_client` لإدارة اتصالات خوادم MCP وكشف مجموعات الأدوات المدمجة.

```python
from mcp_agent.mcp.mcp_aggregator import MCPAggregator

async with MCPAggregator.create(server_names=["fetch", "filesystem"]) as aggregator:
    tools = await aggregator.list_tools()
```

التوثيق: [الاتصال بخوادم MCP](https://docs.mcp-agent.com/mcp-agent-sdk/core-components/connecting-to-mcp-servers) • الأمثلة: [`examples/basic/mcp_server_aggregator`](./examples/basic/mcp_server_aggregator/).

<a id="cloud-deployment"></a>
## النشر إلى السحابة

انشر إلى mcp-agent Cloud للحصول على تنفيذ Temporal مُدار وأسرار ونقاط نهاية MCP عبر HTTPS.

```bash
uvx mcp-agent login
uvx mcp-agent deploy my-agent
uvx mcp-agent cloud apps list
```

التوثيق: [نظرة عامة على السحابة](https://docs.mcp-agent.com/cloud/overview) • [البدء السريع للنشر](https://docs.mcp-agent.com/cloud/deployment-quickstart) • الأمثلة: [`examples/cloud`](./examples/cloud/).

<a id="examples"></a>
## الأمثلة

تصفّح [gallery.md](gallery.md) للاطّلاع على أمثلة قابلة للتشغيل ومقاطع فيديو توضيحية ومشاريع مجتمعية مجمّعة حسب المفهوم. يذكر كل مدخل صفحة التوثيق والأمر اللازمين لتشغيله محلياً.

<a id="faqs"></a>
## الأسئلة الشائعة

<a id="what-are-the-core-benefits-of-using-mcp-agent"></a>
### ما الفوائد الأساسية لاستخدام mcp-agent؟

يقدّم mcp-agent نهجاً مبسّطاً لبناء وكلاء الذكاء الاصطناعي باستخدام الإمكانات التي تكشفها خوادم **MCP** (Model Context Protocol).

بروتوكول MCP منخفض المستوى إلى حد كبير، ويتولّى هذا الإطار تفاصيل الاتصال بالخوادم والعمل مع نماذج اللغة الكبيرة والتعامل مع الإشارات الخارجية (مثل إدخال الإنسان) ودعم الحالة المستمرة عبر التنفيذ المتين. يتيح لك ذلك، بصفتك مطوّراً، التركيز على منطق العمل الأساسي لتطبيق الذكاء الاصطناعي الخاص بك.

الفوائد الأساسية:

- 🤝 **التشغيل البيني (Interoperability)**: يضمن أن أي أداة تكشفها أي عدد من خوادم MCP يمكن أن تتصل بوكلائك بسلاسة.
- ⛓️ **التركيب والتخصيص**: ينفّذ تدفقات عمل محدّدة جيداً، لكن بطريقة قابلة للتركيب تتيح تدفقات عمل مركّبة وتخصيصاً كاملاً لمزوّد النموذج والتسجيل والمنسّق وغيرها.
- 💻 **تحكّم برمجي في التدفق**: يُبقي الأمور بسيطة إذ يكتب المطوّرون كوداً بدلاً من التفكير بالرسوم والعُقد والحواف. للمنطق المتفرّع تكتب عبارات `if`. وللحلقات تستخدم حلقات `while`.
- 🖐️ **إدخال الإنسان والإشارات**: يدعم إيقاف تدفقات العمل مؤقتاً بانتظار إشارات خارجية، مثل إدخال الإنسان، وتُكشف كاستدعاءات أدوات يمكن للوكيل تنفيذها.

<a id="do-you-need-an-mcp-client-to-use-mcp-agent"></a>
### هل تحتاج إلى عميل MCP لاستخدام mcp-agent؟

لا، يمكنك استخدام mcp-agent في أي مكان، لأنه ينشئ MCPClient نيابةً عنك. يتيح لك ذلك الاستفادة من خوادم MCP خارج مضيفي MCP مثل Claude Desktop.

فيما يلي جميع الطرق التي يمكنك بها إعداد تطبيق mcp-agent:

<a id="mcp-agent-server"></a>
#### خادم MCP-Agent

يمكنك كشف تطبيقات mcp-agent كخوادم MCP بذاتها (انظر [المثال](./examples/mcp_agent_server))، مما يتيح لعملاء MCP التفاعل مع تدفقات عمل ذكاء اصطناعي متقدّمة باستخدام واجهة الأدوات القياسية لخوادم MCP. هذا فعلياً خادم للخوادم.

<a id="mcp-client-or-host"></a>
#### عميل MCP أو مضيفه

يمكنك تضمين mcp-agent في عميل MCP مباشرةً لإدارة التنسيق عبر عدة خوادم MCP.

<a id="standalone"></a>
#### قائم بذاته

يمكنك استخدام تطبيقات mcp-agent بشكل قائم بذاته (أي أنها ليست جزءاً من عميل MCP). جميع [`examples`](/examples/) تطبيقات قائمة بذاتها.

<a id="how-do-i-deploy-to-cloud"></a>
### كيف أنشر إلى السحابة؟

نفّذ `uvx mcp-agent deploy <app-name>` بعد تسجيل الدخول باستخدام `uvx mcp-agent login`. تحزم واجهة سطر الأوامر مشروعك وتهيّئ الأسرار وتكشف نقطة نهاية MCP مدعومة ببيئة تشغيل Temporal متينة. راجع [البدء السريع للسحابة](https://docs.mcp-agent.com/get-started/
cloud) للحصول على لقطات شاشة ومخرجات CLI خطوة بخطوة.

<a id="where-is-the-api-reference"></a>
### أين مرجع واجهة برمجة التطبيقات؟

كل فئة ومزخرف وأمر في واجهة سطر الأوامر موثّق على [docs.mcp-agent.com](https://docs.mcp-agent.com). صُمّم [مرجع API](https://docs.mcp-agent.com/reference) وملف [`llms-full.txt`](https://docs.mcp-agent.com/llms-full.txt) بحيث تتمكّن نماذج اللغة الكبيرة (أو أنت) من استيعاب كامل السطح بسهولة.

<a id="tell-me-a-fun-fact"></a>
### أخبرني بحقيقة طريفة

فكّرت في تسمية هذا المشروع _سلسلة_ (silsila)، وتعني سلسلة الأحداث بالأردية. اسم mcp-agent أكثر مباشرة، لكن لا يزال هناك مفاجأة في المشروع تحيةً لـ silsila.

<a id="contributing"></a>
## المساهمة

نرحّب بمساهمات من كل حجم — إصلاح العلل والأمثلة الجديدة والتوثيق وطلبات المزايا. ابدأ بـ [CONTRIBUTING.md](./CONTRIBUTING.md)، أو افتح نقاشاً، أو مرّ على [Discord](https://lmai.link/discord/mcp-agent).

لن يكون mcp-agent ممكناً دون الجهود الدؤوبة لكثير من المساهمين في المصادر المفتوحة. شكراً لكم!

<p align="center">
  <a href="https://github.com/lastmile-ai/mcp-agent/graphs/contributors">
    <img src="https://contrib.rocks/image?repo=lastmile-ai/mcp-agent" alt="Contributor faces" />
  </a>
</p>

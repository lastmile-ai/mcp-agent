<p align="center">
  <a href="./README.md">English</a> | <strong>العربية</strong>
</p>

# أبسط استخدام لـ MCP Agent - Hello World!

يستخدم تطبيق MCP Agent هذا عميلاً للاتصال بـ [خادم fetch](https://github.com/modelcontextprotocol/servers/tree/main/src/fetch) و[خادم filesystem](https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem) لطباعة الأدوات المتاحة لكل خادم MCP.

```plaintext
┌──────────┐      ┌──────────────┐
│  Client  │──┬──▶│  Fetch       │
└──────────┘  │   │  MCP Server  │
              │   └──────────────┘
              │   ┌──────────────┐
              └──▶│  Filesystem  │
                  │  MCP Server  │
                  └──────────────┘
```

## `1` إعداد التطبيق

أولاً، استنسخ المستودع وانتقل إلى مثال hello world:

```bash
git clone https://github.com/lastmile-ai/mcp-agent.git
cd mcp-agent/examples/basic/mcp_hello_world
```

ثبّت `uv` (إن لم يكن لديك):

```bash
pip install uv
```

زامن تبعيات مشروع `mcp-agent`:

```bash
uv sync
```

ثبّت المتطلبات الخاصة بهذا المثال:

```bash
uv pip install -r requirements.txt
```

## `2` إعداد الأسرار ومتغيّرات البيئة

انسخ الأسرار ومتغيّرات البيئة وأعدّها:

```bash
cp mcp_agent.secrets.yaml.example mcp_agent.secrets.yaml
```

ثم افتح `mcp_agent.secrets.yaml` وأضف مفتاح API لنموذج اللغة المفضّل لديك ومفاتيح/رموز خوادم MCP الخاصة بك.

## `3` التشغيل محلياً

شغّل تطبيق MCP Agent:

```bash
uv run main.py
```

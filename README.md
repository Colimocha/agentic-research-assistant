# 🔎 Agentic Research Assistant

A command-line **AI agent** that doesn't just answer questions — it *takes
actions in a loop* to complete multi-step research tasks. Give it a question and
it decides on its own to search the web, do exact math, and record findings to a
persistent notebook, iterating until it has a well-supported answer.

Built with the [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python)
and **Claude Opus 4.8**.

---

## Why this is more than an API wrapper

The core idea is the **agentic loop**: the model is given tools and left to
drive itself. It plans, calls a tool, reads the result, reasons about it, and
decides what to do next — repeating until the task is done. This project uses
the SDK's `tool_runner` to run that loop, so the control flow is handled for you
while you focus on designing good tools.

```
        ┌──────────────────────────────────────────────┐
        │                 ResearchAgent                 │
        │                                               │
  you ──►  ┌─────────┐   plans    ┌──────────────────┐  │
        │  │  Claude │ ─────────► │   tool_runner    │  │
        │  │ Opus 4.8│ ◄───────── │  (agentic loop)  │  │
        │  └─────────┘  results   └────────┬─────────┘  │
        │                                  │            │
        │                     ┌────────────┼───────────┐│
        │                     ▼            ▼           ▼│
        │               web_search   calculate    notes ││ ← tools
        │              (server-side)  (local)   (memory)││
        └──────────────────────────────────────────────┘
```

**Tools the agent can use**

| Tool                     | Runs where          | Purpose                                   |
| ------------------------ | ------------------- | ----------------------------------------- |
| `web_search`             | Anthropic servers   | Find current information on the web        |
| `web_fetch`              | Anthropic servers   | Read the full content of a specific URL    |
| `calculate`              | Locally (sandboxed) | Exact arithmetic via a safe AST evaluator |
| `save_note` / `read_notes` | Locally           | Durable memory across turns and sessions  |

`web_search` and `web_fetch` work as a pair — search to find sources, then
fetch to read a page in full.

The calculator is a nice detail: instead of `eval()`, it parses the expression
to an AST and only evaluates whitelisted arithmetic nodes — so a
model-supplied string can't execute arbitrary code.

---

## Quick start

```bash
# 1. Install dependencies (a virtualenv is recommended)
pip install -r requirements.txt

# 2. Add your API key
cp .env.example .env      # then edit .env and paste your key
export ANTHROPIC_API_KEY=sk-ant-...   # or rely on the .env file

# 3a. Chat in the terminal (answers stream token-by-token)
python -m src.cli

# 3b. …or launch the web UI
uvicorn src.web:app --reload    # then open http://127.0.0.1:8000
```

Example session:

```
you › What's the population of Tokyo, and how many times larger is it than Paris?

…thinking

agent › Tokyo's metropolitan population is ~14 million and Paris (city proper)
is ~2.1 million, so Tokyo is roughly 6.7× larger. [sources cited inline]
```

---

## Project layout

```
agentic-research-assistant/
├── src/
│   ├── agent.py           # the agentic loop (streaming tool_runner) + system prompt
│   ├── tools.py           # custom tools + safe arithmetic evaluator
│   ├── cli.py             # streaming terminal chat interface
│   ├── web.py             # FastAPI app: streams tokens over HTTP
│   └── static/index.html  # single-page chat UI (theme-aware, vanilla JS)
├── tests/
│   ├── test_tools.py      # tool logic + calculator injection resistance
│   └── test_web.py        # streaming HTTP plumbing (agent stubbed out)
├── requirements.txt
└── .env.example
```

## Running the tests

```bash
pytest
```

The 12 tests exercise the tool logic (including the calculator's injection
resistance and the notebook round-trip) and the web streaming layer (with the
LLM stubbed out), so they require **no API key**.

---

## What I'd build next

- Swap the flat notebook for a small vector store (RAG) so memory scales.
- Add per-user auth and persist conversations to a database.
- Add evals — a scored test set that measures answer quality across model versions.

---

## License

MIT

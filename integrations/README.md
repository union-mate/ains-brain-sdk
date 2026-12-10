# AINS Brain — Framework Integrations & Templates

Drop-in adapters connecting [AINS Brain](https://brain.ai-no-te.io) dated long-term memory (`as_of` time travel, verbatim `source_text`, `update` vs `never_true` corrections, free GDPR export/delete) to popular agent frameworks and automation tools.

| Ecosystem | Directory | Language / Format | Quick Start |
|---|---|---|---|
| **MCP (Claude, Cursor, Windsurf, Antigravity)** | [`../mcp/`](../mcp/README.md) | TypeScript (`npm`) | `npx -y ains-brain-mcp` |
| **Vercel AI SDK** | [`./vercel-ai/`](./vercel-ai/README.md) | TypeScript (`npm`) | `npm install ains-brain ains-brain-ai-sdk` |
| **LangGraph** | [`./langgraph/`](./langgraph/README.md) | Python | Copy `memory_nodes.py` |
| **OpenAI Agents SDK** | [`./openai-agents/`](./openai-agents/README.md) | Python | Copy `tools.py` |
| **Google ADK** | [`./google-adk/`](./google-adk/README.md) | Python | Copy `tools.py` |
| **CrewAI** | [`./crewai/`](./crewai/README.md) | Python (`pip`) | `pip install --pre crewai-ains-brain` |
| **n8n** | [`./n8n/`](./n8n/README.md) | Workflow JSON | Import `ains-brain-memory.n8n.json` |

All adapters work with a **free sandbox key** (`ainsb_test_...`, no credit card) from [dev-brain.ai-no-te.io](https://dev-brain.ai-no-te.io).

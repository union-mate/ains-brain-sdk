# langchain-ains-brain

LangChain and LangGraph tools for [AINS Brain](https://brain.ai-no-te.io/?ref=langchain): long-term memory per end user.

- A newer fact replaces an older one; the older one stays on record.
- Recall can answer as things stood on a past date (`as_of`).
- Export and delete of one end user are free.

Status: public beta; storing, recall, `as_of`, corrections and history are in preview.

## Install

```bash
pip install "langchain-ains-brain>=0.1.0b1" langchain langgraph
```

`langchain` is for the `create_agent` example and `langgraph` for graphs; the tools themselves need only
`langchain-core`.

Get a test key (`ainsb_test_…`, free, no card) at https://dev-brain.ai-no-te.io/?ref=langchain and set
`AINS_BRAIN_API_KEY`. Test keys reach a sandbox with a demo person.

## Use

Build the tools per end user, so the model can never read or change another end user's memory:

```python
from langchain.agents import create_agent
from langchain_ains_brain import ains_brain_tools

def agent_for(user_id: str):
    # recall, retain, correct, history; one shared client
    return create_agent(your_model, tools=ains_brain_tools(user_id=user_id))

agent = agent_for("user-123")
result = agent.invoke({"messages": [{"role": "user", "content": "I moved to Tokyo. Where do I live?"}]})
print(result["messages"][-1].content)
```

`"user-123"` is your own opaque id for the end user (never an email). A `user_id` the model sends is dropped. Keep
the API key on your server. The tools also work in a LangGraph `ToolNode`. One tool alone:
`AinsBrainRecallTool(user_id=user_id)`.

## Tools

| Tool | Does |
|---|---|
| `ains_brain_retain` | Stores what the end user said, with when it was said. |
| `ains_brain_recall` | Returns facts that answer a question, each with its source sentence; `as_of` answers as of a date. |
| `ains_brain_correct` | `update`: it was true and no longer is. `never_true`: it was never right. |
| `ains_brain_history` | Lists every change to one fact, oldest first. |

## Settings (every tool, and `ains_brain_tools(...)`)

| Setting | Default |
|---|---|
| `user_id` | required; the end user whose memory the tool uses |
| `as_user_id` | none; another end user acting under a grant (then `ains_brain_correct` offers only `update`) |
| `api_key` | `AINS_BRAIN_API_KEY` from the environment; never serialized with the tool |
| `base_url` | the client's own |
| `client` | a new `ains_brain.AinsBrain` |

A failed call raises the `ains-brain` client's typed errors (for example `BalanceEmptyError`, `NotFoundError`).

## LangGraph nodes: recall before, retain after

For a graph that reads memory on every turn, without the model choosing to:

```python
from langgraph.graph import StateGraph, START, END
from langchain_ains_brain import make_memory_nodes

recall_node, retain_node = make_memory_nodes()   # AINS_BRAIN_API_KEY from the environment

graph = StateGraph(YourState)                     # with user_message, memory_context, recalled_facts
graph.add_node("recall", recall_node)
graph.add_node("agent", your_agent_node)          # reads state["memory_context"]
graph.add_node("retain", retain_node)
graph.add_edge(START, "recall")
graph.add_edge("recall", "agent")
graph.add_edge("agent", "retain")
graph.add_edge("retain", END)
app = graph.compile()

app.invoke({"user_message": "I moved to Tokyo."}, config={"configurable": {"user_id": "user-123"}})
```

The end user comes from `make_memory_nodes(user_id=...)` or from `config["configurable"]["user_id"]`, never from the
graph state. On a server where clients send the run's config themselves (a hosted LangGraph server, say), set
`user_id` there from the signed-in user in your auth handler, or make the nodes per user with `user_id=`, so that a
client cannot name another user. A `user_message` over 32,000 bytes of UTF-8 is not stored; the node says so in
`memory_retain_skipped`.

## Tests

```bash
pip install -e ".[test]" && python -m pytest tests     # offline: a fake HTTP layer, no key
```

They include LangChain's standard tool tests (`langchain-tests`).

## Links

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=langchain)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=langchain)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/langgraph)

MIT licence.

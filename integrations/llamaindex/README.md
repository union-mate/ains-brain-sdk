# llama-index-tools-ains-brain

A LlamaIndex tool spec for [AINS Brain](https://brain.ai-no-te.io/?ref=llamaindex): long-term memory per end user.

- A newer fact replaces an older one; the older one stays on record.
- Recall can answer as things stood on a past date (`as_of`).
- Export and delete of one end user are free.

Status: public beta; storing, recall, `as_of`, corrections and history are in preview.

## Install

```bash
pip install "llama-index-tools-ains-brain>=0.1.0b1"
```

Get a test key (`ainsb_test_…`, free, no card) at https://dev-brain.ai-no-te.io/?ref=llamaindex and set
`AINS_BRAIN_API_KEY`. Test keys reach a sandbox with a demo person.

## Use

Make one spec per end user, so the model can never read or change another end user's memory:

```python
from llama_index.core.agent.workflow import FunctionAgent
from llama_index.tools.ains_brain import AinsBrainToolSpec

def concierge_for(user_id: str) -> FunctionAgent:
    tools = AinsBrainToolSpec(user_id).to_tool_list()  # recall_facts, remember_fact, correct_fact, fact_history
    return FunctionAgent(tools=tools, llm=your_llm,
                         system_prompt="Check memory before answering; record what the user tells you has changed.")

response = await concierge_for("user-123").run("I moved to Tokyo. Where do I live?")
print(response)
```

`"user-123"` is your own opaque id for the end user (never an email). A `user_id` the model sends is dropped. Keep the
API key on your server.

## Tools

| Tool | Does |
|---|---|
| `remember_fact` | Stores what the end user said, with when it was said. |
| `recall_facts` | Returns facts that answer a question, each with its source sentence; `as_of` answers as of a date. |
| `correct_fact` | `update`: it was true and no longer is. `never_true`: it was never right. |
| `fact_history` | Lists every change to one fact, oldest first. |

## Settings (`AinsBrainToolSpec(user_id, ...)`)

| Setting | Default |
|---|---|
| `user_id` | required; the end user whose memory the tools use |
| `as_user_id` | none; another end user acting under a grant (then `correct_fact` offers only `update`) |
| `api_key` | `AINS_BRAIN_API_KEY` from the environment |
| `base_url` | the client's own |
| `client` | a new `ains_brain.AinsBrain` |

A failed call raises the `ains-brain` client's typed errors (for example `BalanceEmptyError`, `NotFoundError`); input
outside a tool's schema raises a validation error before any call. A LlamaIndex agent hands either back to the model
as the tool's error.

## Tests

```bash
pip install -e ".[test]" && python -m pytest tests     # offline: a fake HTTP layer and a scripted model, no key
```

## Links

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=llamaindex)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=llamaindex)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/llamaindex)

MIT licence.

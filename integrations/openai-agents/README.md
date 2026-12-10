# ains-brain-openai-agents

OpenAI Agents SDK tools for [AINS Brain](https://brain.ai-no-te.io/?ref=openai-agents): long-term memory per end user.

- A newer fact replaces an older one; the older one stays on record.
- Recall can answer as things stood on a past date (`as_of`).
- Export and delete of one end user are free.

Status: public beta; storing, recall, `as_of`, corrections and history are in preview.

## Install

```bash
pip install "ains-brain-openai-agents>=0.1.0b1"
```

Get a test key (`ainsb_test_…`, free, no card) at https://dev-brain.ai-no-te.io/?ref=openai-agents and set
`AINS_BRAIN_API_KEY`. Test keys reach a sandbox with a demo person.

## Use

Make the tools per end user, so the model can never read or change another end user's memory:

```python
from agents import Agent, Runner
from ains_brain_openai_agents import ains_brain_tools

def concierge_for(user_id: str) -> Agent:
    return Agent(
        name="Concierge",
        instructions="Check memory before answering; record what the user tells you has changed.",
        tools=ains_brain_tools(user_id),  # recall_facts, remember_fact, correct_fact, fact_history
    )

result = Runner.run_sync(concierge_for("user-123"), "I moved to Tokyo. Where do I live?")
print(result.final_output)
```

`"user-123"` is your own opaque id for the end user (never an email). The tool schemas are strict; a `user_id` the
model sends anyway is dropped. Keep the API key on your server. Text and note limits are checked when a tool runs, not
in the schema the model sees (strict mode takes no length keywords).

## Tools

| Tool | Does |
|---|---|
| `remember_fact` | Stores what the end user said, with when it was said. |
| `recall_facts` | Returns facts that answer a question, each with its source sentence; `as_of` answers as of a date. |
| `correct_fact` | `update`: it was true and no longer is. `never_true`: it was never right. |
| `fact_history` | Lists every change to one fact, oldest first. |

## Settings (`ains_brain_tools(user_id, ...)`)

| Setting | Default |
|---|---|
| `user_id` | required; the end user whose memory the tools use |
| `as_user_id` | none; another end user acting under a grant (then `correct_fact` offers only `update`) |
| `api_key` | `AINS_BRAIN_API_KEY` from the environment |
| `base_url` | the client's own |
| `client` | a new `ains_brain.AinsBrain` |
| `failure_error_function` | the SDK's own: the model gets a fixed error message. `None` stops the run: `Runner` raises `agents.exceptions.UserError`, whose `__cause__` is the `ains-brain` client's typed error (for example `BalanceEmptyError`, `NotFoundError`). |

## Tests

```bash
pip install -e ".[test]" && python -m pytest tests     # offline: a fake HTTP layer and a scripted model, no key
```

## Links

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=openai-agents)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=openai-agents)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/openai-agents)

MIT licence.

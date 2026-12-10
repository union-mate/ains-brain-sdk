# crewai-ains-brain

CrewAI tools for [AINS Brain](https://brain.ai-no-te.io/?ref=crewai): long-term memory per end user.

- A newer fact replaces an older one; the older one stays on record.
- Recall can answer as things stood on a past date (`as_of`).
- Export and delete of one end user are free.

Status: public beta; this package is in beta. `as_of`, corrections and history are in preview.

## Install

```bash
pip install --pre crewai-ains-brain
```

Get a test key (`ainsb_test_…`, free, no card) at https://dev-brain.ai-no-te.io/?ref=crewai and set
`AINS_BRAIN_API_KEY`. Test keys reach a sandbox with a demo person. New accounts also get free live credit, no card.

## Use

```python
from crewai import Agent
from crewai_ains_brain import AinsBrainRecallTool, AinsBrainRetainTool

agent = Agent(
    role="Customer concierge",
    goal="Use each customer's latest details",
    backstory="Checks memory before answering and records what changed.",
    tools=[AinsBrainRecallTool(), AinsBrainRetainTool()],
)
```

All four tools sharing one client: `from crewai_ains_brain import ains_brain_tools`, then `tools=ains_brain_tools()`.

`user_id` is your own opaque id for the end user (never an email). Keep the API key on your server.

## Tools

| Tool | Does |
|---|---|
| `AinsBrainRetainTool` | Stores what the end user said, with when it was said. |
| `AinsBrainRecallTool` | Returns facts that answer a question, each with its source sentence; `as_of` answers as of a date. |
| `AinsBrainCorrectTool` | `update`: it was true and no longer is. `never_true`: it was never right. |
| `AinsBrainHistoryTool` | Lists every change to one fact, oldest first. |

## Settings (every tool, and `ains_brain_tools(...)`)

| Setting | Default |
|---|---|
| `api_key` | `AINS_BRAIN_API_KEY` from the environment; never serialized with the tool |
| `base_url` | the client's own |
| `as_user_id` | none; another end user acting under a grant |
| `client` | a new `ains_brain.AinsBrain` |

A failed call raises the `ains-brain` client's typed errors (for example `BalanceEmptyError`, `NotFoundError`).

## Links

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=crewai)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=crewai)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/crewai)

MIT licence.

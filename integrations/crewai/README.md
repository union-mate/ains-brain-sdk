# crewai-ains-brain

CrewAI tools for [AINS Brain](https://brain.ai-no-te.io/?ref=crewai): long-term memory per end user.

- A newer fact replaces an older one; the older one stays on record.
- Recall can answer as things stood on a past date (`as_of`).
- Export and delete of one end user are free.

Status: public beta; storing, recall, `as_of`, corrections and history are in preview.

## Install

```bash
pip install --pre crewai-ains-brain
```

Get a test key (`ainsb_test_…`, free, no card) at https://dev-brain.ai-no-te.io/?ref=crewai and set
`AINS_BRAIN_API_KEY`. Test keys reach a sandbox with a demo person.

## Use

Build the tools per end user, so the model can never read or change another end user's memory:

```python
from crewai import Agent
from crewai_ains_brain import ains_brain_tools

def concierge_for(user_id: str) -> Agent:
    return Agent(
        role="Customer concierge",
        goal="Use each customer's latest details",
        backstory="Checks memory before answering and records what changed.",
        tools=ains_brain_tools(user_id=user_id),  # recall, retain, correct, history; one shared client
    )
```

One tool alone: `AinsBrainRecallTool(user_id=user_id)`. `user_id` is your own opaque id for the end user (never an
email). Keep the API key on your server.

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
| `user_id` | required; the end user whose memory the tool uses |
| `as_user_id` | none; another end user acting under a grant (then `ains_brain_correct` offers only `update`) |
| `api_key` | `AINS_BRAIN_API_KEY` from the environment; never serialized with the tool |
| `base_url` | the client's own |
| `client` | a new `ains_brain.AinsBrain` |

Results are never cached by CrewAI: memory changes between calls.

A failed call raises the `ains-brain` client's typed errors (for example `BalanceEmptyError`, `NotFoundError`).

## Links

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=crewai)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=crewai)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/crewai)

MIT licence.

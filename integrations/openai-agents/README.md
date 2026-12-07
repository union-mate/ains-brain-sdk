# OpenAI Agents SDK + AINS Brain

Give any `openai-agents` `Agent` dated long-term memory with verbatim `source_text` and point-in-time `as_of` recall.

## Install

```bash
pip install --pre ains-brain openai-agents
```

## Usage

```python
from agents import Agent, Runner
from tools import create_ains_brain_tools

agent = Agent(
    name="Concierge",
    instructions="Use recall_facts before answering returning users and remember_fact when they share updates.",
    tools=create_ains_brain_tools("opaque-user-1"),
)
result = Runner.run_sync(agent, "I moved to Tokyo last week. Where do I live now?")
print(result.final_output)
```

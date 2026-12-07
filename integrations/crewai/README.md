# CrewAI + AINS Brain

Drop-in `BaseTool` classes giving CrewAI agents persistent, bi-temporal per-user memory.

## Install

```bash
pip install --pre ains-brain crewai
```

## Usage

```python
from crewai import Agent
from tools import AinsBrainRetainTool, AinsBrainRecallTool

support_agent = Agent(
    role="Customer Concierge",
    goal="Remember returning customers' latest preferences and order details accurately",
    backstory="Always checks AINS Brain before answering and records new updates.",
    tools=[AinsBrainRecallTool(), AinsBrainRetainTool()],
)
```

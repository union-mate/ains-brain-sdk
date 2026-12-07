# Google ADK + AINS Brain

Attach dated long-term memory directly to any Google ADK `LlmAgent`.

## Install

```bash
pip install --pre ains-brain google-adk
```

## Usage

```python
from google.adk.agents import LlmAgent
from tools import retain_user_memory, recall_user_memory, correct_user_memory

agent = LlmAgent(
    name="support_assistant",
    model="gemini-2.5-flash",
    instruction="Recall dated facts before answering returning users; retain meaningful updates.",
    tools=[retain_user_memory, recall_user_memory, correct_user_memory],
)
```

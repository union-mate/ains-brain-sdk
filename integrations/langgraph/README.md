# LangGraph + AINS Brain

Add dated, bi-temporal long-term memory (`as_of`, verbatim `source_text`, automatic supersession) to any LangGraph `StateGraph`.

## Install

```bash
pip install --pre ains-brain langgraph
```

## Usage

```python
from langgraph.graph import StateGraph, START, END
from memory_nodes import AgentMemoryState, make_langgraph_memory_nodes

recall_node, retain_node = make_langgraph_memory_nodes()

graph = StateGraph(AgentMemoryState)
graph.add_node("recall", recall_node)
graph.add_node("agent", your_agent_node)  # reads state["memory_context"]
graph.add_node("retain", retain_node)

graph.add_edge(START, "recall")
graph.add_edge("recall", "agent")
graph.add_edge("agent", "retain")
graph.add_edge("retain", END)
app = graph.compile()
```

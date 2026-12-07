"""Drop-in AINS Brain memory nodes for LangGraph."""

from __future__ import annotations

import os
from typing import Any, TypedDict

from ains_brain import AinsBrain


class AgentMemoryState(TypedDict, total=False):
    user_id: str
    user_message: str
    as_of: str | None
    memory_context: str
    recalled_facts: list[dict[str, Any]]
    assistant_reply: str


def make_langgraph_memory_nodes(brain: AinsBrain | None = None, *, limit: int = 8):
    """Returns `(recall_node, retain_node)` compatible with `StateGraph.add_node`."""
    client = brain or AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"])

    def recall_node(state: AgentMemoryState) -> dict[str, Any]:
        res = client.recall(
            state["user_id"],
            state["user_message"],
            as_of=state.get("as_of"),
            limit=limit,
        )
        facts = res.get("facts", [])
        lines = [
            f"- [{f.get('id')}] {f.get('fact')} (said_at={f.get('said_at')}; source=\"{f.get('source_text', '')}\")"
            for f in facts
        ]
        return {
            "recalled_facts": facts,
            "memory_context": "\n".join(lines),
        }

    def retain_node(state: AgentMemoryState) -> dict[str, Any]:
        text = (state.get("user_message") or "").strip()
        if len(text) >= 8:
            client.retain(state["user_id"], text)
        return {}

    return recall_node, retain_node

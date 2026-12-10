"""Recall and retain as LangGraph nodes: memory is read before the agent node and the user's message stored after it.

Whose memory: a ``user_id`` fixed when the nodes are made, or else ``config["configurable"]["user_id"]`` given by your
app at ``invoke`` time. Never the graph state, which nodes (and so a model's output) can write.
"""
# No `from __future__ import annotations` here: LangGraph reads the `config` annotation at runtime to pass the config.

import os
from typing import Any, TypedDict

from ains_brain import AinsBrain
from langchain_core.runnables import RunnableConfig


_MAX_TEXT_BYTES = 32000


class MemoryState(TypedDict, total=False):
    user_message: str
    as_of: str | None
    memory_context: str
    recalled_facts: list[dict[str, Any]]
    memory_retain_skipped: str


def _whose(fixed: str | None, config: RunnableConfig | None) -> str:
    if fixed:
        return fixed
    user_id = ((config or {}).get("configurable") or {}).get("user_id")
    if not user_id:
        raise ValueError('No end user: make the nodes with user_id= or invoke with config={"configurable": {"user_id": ...}}.')
    return user_id


def make_memory_nodes(brain: AinsBrain | None = None, *, user_id: str | None = None, limit: int = 8,
                      min_chars: int = 8, as_user_id: str | None = None):
    """``(recall_node, retain_node)`` for ``StateGraph.add_node``. recall_node sets ``memory_context`` (one line per fact,
    with its id, date and source sentence) and ``recalled_facts``; retain_node stores ``user_message`` when it has at
    least ``min_chars`` characters and at most 32,000 bytes of UTF-8 (a longer one is not stored, and the node says so
    in ``memory_retain_skipped``)."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be 1 to 50.")
    as_user_id = as_user_id or None
    if brain is None:
        key = os.environ.get("AINS_BRAIN_API_KEY")
        if not key:
            raise ValueError("No AINS Brain API key: pass brain= or set AINS_BRAIN_API_KEY.")
        brain = AinsBrain(api_key=key)
    client = brain

    def recall_node(state: MemoryState, config: RunnableConfig | None = None) -> dict[str, Any]:
        query = (state.get("user_message") or "").strip()
        if not query:
            return {"recalled_facts": [], "memory_context": ""}
        res = client.recall(_whose(user_id, config), query[:1000], as_of=state.get("as_of"), limit=limit,
                            as_user_id=as_user_id)
        facts = res.get("facts", [])
        lines = [f"- [{f.get('id')}] {f.get('fact')} (said_at={f.get('said_at')}; source=\"{f.get('source_text', '')}\")"
                 for f in facts]
        return {"recalled_facts": facts, "memory_context": "\n".join(lines)}

    def retain_node(state: MemoryState, config: RunnableConfig | None = None) -> dict[str, Any]:
        text = (state.get("user_message") or "").strip()
        if len(text.encode("utf-8")) > _MAX_TEXT_BYTES:
            return {"memory_retain_skipped": f"user_message is over {_MAX_TEXT_BYTES} bytes of UTF-8"}
        if len(text) >= min_chars:
            client.retain(_whose(user_id, config), text, as_user_id=as_user_id)
        return {}

    return recall_node, retain_node

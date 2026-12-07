"""Drop-in AINS Brain function tools for the OpenAI Agents SDK."""

from __future__ import annotations

import os
from typing import Any

from ains_brain import AinsBrain

try:
    from agents import function_tool
except ImportError:
    def function_tool(fn):  # type: ignore[misc]
        return fn


def create_ains_brain_tools(user_id: str, *, brain: AinsBrain | None = None, as_user_id: str | None = None):
    """Returns `[remember_fact, recall_facts, correct_fact]` ready for `Agent(tools=...)`."""
    client = brain or AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"])

    @function_tool
    def remember_fact(text: str, occurred_at: str | None = None) -> dict[str, Any]:
        """Store what the user said as dated, sourced long-term memory."""
        return client.retain(user_id, text, occurred_at=occurred_at, as_user_id=as_user_id)

    @function_tool
    def recall_facts(query: str, as_of: str | None = None, limit: int = 8) -> dict[str, Any]:
        """Recall dated facts answering a query, optionally as_of an ISO-8601 past date."""
        return client.recall(user_id, query, as_of=as_of, limit=limit, as_user_id=as_user_id)

    @function_tool
    def correct_fact(fact_id: str, kind: str, note: str | None = None) -> dict[str, Any]:
        """Correct a fact: kind='update' (no longer true) or kind='never_true' (wrong)."""
        return client.correct(user_id, fact_id, kind, note=note, as_user_id=as_user_id)

    return [remember_fact, recall_facts, correct_fact]

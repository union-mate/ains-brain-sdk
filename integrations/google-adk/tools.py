"""Drop-in AINS Brain tools for Google ADK (Agent Development Kit)."""

from __future__ import annotations

import os
from typing import Any

from ains_brain import AinsBrain

_brain: AinsBrain | None = None


def _client() -> AinsBrain:
    global _brain
    if _brain is None:
        _brain = AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"])
    return _brain


def retain_user_memory(user_id: str, text: str, occurred_at: str | None = None) -> dict[str, Any]:
    """Store what an end user said as dated, sourced facts in AINS Brain.

    Args:
        user_id: Opaque end-user ID (1-128 chars, never an email).
        text: Verbatim user statement or preference update.
        occurred_at: Optional ISO-8601 timestamp with timezone offset or Z.
    """
    return _client().retain(user_id, text, occurred_at=occurred_at)


def recall_user_memory(user_id: str, query: str, as_of: str | None = None, limit: int = 8) -> dict[str, Any]:
    """Recall dated facts answering a question for an end user.

    Args:
        user_id: Opaque end-user ID.
        query: Plain-language question to answer from stored facts.
        as_of: Optional ISO-8601 timestamp with timezone to inspect what held on a past date.
        limit: Max number of facts to return (1-50).
    """
    return _client().recall(user_id, query, as_of=as_of, limit=limit)


def correct_user_memory(user_id: str, fact_id: str, kind: str, note: str | None = None) -> dict[str, Any]:
    """Correct a stored fact: kind='update' (no longer true) or kind='never_true' (wrong)."""
    return _client().correct(user_id, fact_id, kind, note=note)

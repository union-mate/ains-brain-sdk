"""AINS Brain tool spec for LlamaIndex: store, recall, correct and trace one end user's facts.

The end user (``user_id``) and, under a grant, the acting user (``as_user_id``) are fixed when the spec is made, never
chosen by the model: make one spec per end user (``AinsBrainToolSpec(user_id=...)``). Arguments outside a tool's
schema (a ``user_id`` the model sends, say) are dropped. The API key comes from ``api_key=`` or the
``AINS_BRAIN_API_KEY`` environment variable.
"""

from __future__ import annotations

import json
import os
from typing import Any, Literal

from ains_brain import AinsBrain
from llama_index.core.tools import FunctionTool
from llama_index.core.tools.tool_spec.base import SPEC_FUNCTION_TYPE, BaseToolSpec
from llama_index.core.tools.types import ToolMetadata
from pydantic import BaseModel, Field, field_validator

_TIME = "Optional ISO-8601 time with a time zone (Z or +hh:mm), e.g. 2026-04-01T09:00:00Z"


def _max_bytes(value: str | None, limit: int) -> str | None:
    """The API counts these limits in UTF-8 bytes, not characters."""
    if value is not None and len(value.encode("utf-8")) > limit:
        raise ValueError(f"At most {limit} bytes of UTF-8.")
    return value


class RetainInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=32000, description="The user's statement or update, in their words")
    occurred_at: str | None = Field(None, description=f"{_TIME}: when the user said it, if not now")

    @field_validator("text")
    @classmethod
    def _text_bytes(cls, v: str) -> str:
        return _max_bytes(v, 32000)  # type: ignore[return-value]


class RecallInput(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000, description="A plain-words question to answer from memory")
    as_of: str | None = Field(None, description=f"{_TIME}: answer as things stood at this time")
    limit: int | None = Field(None, ge=1, le=50, description="Most facts to return (default 10)")


class CorrectInput(BaseModel):
    fact_id: str = Field(..., min_length=1, description="The fact id returned by recall_facts")
    kind: Literal["update", "never_true"] = Field(
        ..., description="update: it was true and no longer is. never_true: it was never right (only when the user says so)")
    note: str | None = Field(None, max_length=2000, description="Why, in a few words")

    @field_validator("note")
    @classmethod
    def _note_bytes(cls, v: str | None) -> str | None:
        return _max_bytes(v, 2000)


class CorrectUnderGrantInput(CorrectInput):
    """Under a grant the API refuses never_true (it stays with the memory's owner), so only update is offered."""

    kind: Literal["update"] = Field(..., description="update: it was true and no longer is")


class HistoryInput(BaseModel):
    fact_id: str = Field(..., min_length=1, description="The fact id returned by recall_facts")


_RETAIN = ("Store what the user said as long-term memory, with when it was said. A newer fact about the same thing "
           "replaces the older one; the older one stays in history.")
_RECALL = ("Recall facts about the user that answer a question, best match first, each with the sentence it came from. "
           "Pass as_of to ask what was true on a past date.")
_CORRECT = ("Correct a recalled fact by its fact_id. kind 'update': it was true and no longer is (kept in history). kind "
            "'never_true': it was never right (hidden everywhere); use only when the user says so themselves. To store the "
            "new value, use remember_fact.")
_CORRECT_UNDER_GRANT = ("Mark a recalled fact, by its fact_id, as no longer true (kind 'update'; kept in history). To store "
                        "the new value, use remember_fact.")
_HISTORY = ("List every change to one fact, oldest first: recorded, replaced (and by which fact), updated, found never "
            "true.")


def _out(answer: dict) -> str:
    return json.dumps(answer, ensure_ascii=False)


class AinsBrainToolSpec(BaseToolSpec):
    """AINS Brain memory tools for one end user: recall_facts, remember_fact, correct_fact, fact_history."""

    spec_functions: list[SPEC_FUNCTION_TYPE] = ["recall_facts", "remember_fact", "correct_fact", "fact_history"]

    def __init__(self, user_id: str, *, client: AinsBrain | None = None, api_key: str | None = None,
                 base_url: str | None = None, as_user_id: str | None = None) -> None:
        if not user_id:
            raise ValueError("user_id is required: the opaque id of the end user whose memory the tools use.")
        if client is None:
            key = api_key or os.environ.get("AINS_BRAIN_API_KEY")
            if not key:
                raise ValueError("No AINS Brain API key: pass api_key= or set AINS_BRAIN_API_KEY.")
            client = AinsBrain(api_key=key, **({"base_url": base_url} if base_url else {}))
        self._brain = client
        self.user_id = user_id
        self.as_user_id = as_user_id or None  # "" means no grant: never send an empty AINS-As-User header

    def __repr__(self) -> str:
        return f"AinsBrainToolSpec(user_id={self.user_id!r}, as_user_id={self.as_user_id!r})"

    # Each method takes **_ignored: anything else the model sends (a user_id, say) is dropped, never used.

    def remember_fact(self, text: str, occurred_at: str | None = None, **_ignored: Any) -> str:
        """Store what the user said as long-term memory, with when it was said."""
        RetainInput(text=text, occurred_at=occurred_at)
        return _out(self._brain.retain(self.user_id, text, occurred_at=occurred_at, as_user_id=self.as_user_id))

    def recall_facts(self, query: str, as_of: str | None = None, limit: int | None = None, **_ignored: Any) -> str:
        """Recall facts about the user that answer a question; as_of asks what was true on a past date."""
        RecallInput(query=query, as_of=as_of, limit=limit)
        return _out(self._brain.recall(self.user_id, query, as_of=as_of, limit=limit, as_user_id=self.as_user_id))

    def correct_fact(self, fact_id: str, kind: str, note: str | None = None, **_ignored: Any) -> str:
        """Correct a recalled fact: update (no longer true) or never_true (never right)."""
        self._correct_schema().model_validate({"fact_id": fact_id, "kind": kind, "note": note})  # never_true under a grant
        return _out(self._brain.correct(self.user_id, fact_id, kind, note=note, as_user_id=self.as_user_id))

    def fact_history(self, fact_id: str, **_ignored: Any) -> str:
        """List every change to one fact, oldest first."""
        HistoryInput(fact_id=fact_id)
        return _out(self._brain.history(self.user_id, fact_id, as_user_id=self.as_user_id))

    def _correct_schema(self) -> type[CorrectInput]:
        return CorrectUnderGrantInput if self.as_user_id else CorrectInput

    def _metadata(self) -> dict[str, ToolMetadata]:
        grant = bool(self.as_user_id)
        return {
            "remember_fact": ToolMetadata(name="remember_fact", description=_RETAIN, fn_schema=RetainInput),
            "recall_facts": ToolMetadata(name="recall_facts", description=_RECALL, fn_schema=RecallInput),
            "correct_fact": ToolMetadata(name="correct_fact", description=_CORRECT_UNDER_GRANT if grant else _CORRECT,
                                         fn_schema=self._correct_schema()),
            "fact_history": ToolMetadata(name="fact_history", description=_HISTORY, fn_schema=HistoryInput),
        }

    def to_tool_list(self, spec_functions: list[SPEC_FUNCTION_TYPE] | None = None,
                     func_to_metadata_mapping: dict[str, ToolMetadata] | None = None) -> list[FunctionTool]:
        """The tools, each with its full input schema (limits included) and a description for the model."""
        return super().to_tool_list(spec_functions, {**self._metadata(), **(func_to_metadata_mapping or {})})

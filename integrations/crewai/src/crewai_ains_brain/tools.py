"""AINS Brain tools for CrewAI: store, recall, correct and trace one end user's facts.

The end user (``user_id``) and, under a grant, the acting user (``as_user_id``) are fixed when a tool is built, never
chosen by the model: build the tools per end user (``ains_brain_tools(user_id=...)``). The API key comes from
``api_key=`` or the ``AINS_BRAIN_API_KEY`` environment variable; it is never serialized with the tool. Pass ``client=``
to share one ``ains_brain.AinsBrain`` between tools. Results are never cached: memory changes between calls.
"""

from __future__ import annotations

import json
import os
from typing import Any, Literal

from ains_brain import AinsBrain
from crewai.tools import BaseTool, EnvVar
from pydantic import BaseModel, Field, PrivateAttr, field_validator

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
    fact_id: str = Field(..., min_length=1, description="The fact id returned by ains_brain_recall")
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
    fact_id: str = Field(..., min_length=1, description="The fact id returned by ains_brain_recall")


def _never_cache(_args: Any = None, _result: Any = None) -> bool:
    return False


class _AinsBrainTool(BaseTool):
    """Shared settings: whose memory, where the key comes from, one client per tool, no caching."""

    user_id: str = Field(..., min_length=1, description="Opaque id of the end user whose memory this tool uses")
    as_user_id: str | None = Field(default=None, description="Another end user acting on user_id's memory under a grant")
    api_key: str | None = Field(default=None, exclude=True, repr=False,
                                description="AINS Brain API key; default: the AINS_BRAIN_API_KEY environment variable")
    base_url: str | None = Field(default=None, description="API address; default: the client's own")
    client: Any = Field(default=None, exclude=True, repr=False, description="An ains_brain.AinsBrain to use")
    env_vars: list[EnvVar] = Field(default_factory=lambda: [
        EnvVar(name="AINS_BRAIN_API_KEY", description="AINS Brain API key (ainsb_test_… or ainsb_live_…)", required=True),
    ])
    _client: AinsBrain | None = PrivateAttr(default=None)

    def model_post_init(self, __context: Any) -> None:
        self.cache_function = _never_cache
        super().model_post_init(__context)

    def _brain(self) -> AinsBrain:
        if self.client is not None:
            return self.client
        if self._client is None:
            key = self.api_key or os.environ.get("AINS_BRAIN_API_KEY")
            if not key:
                raise ValueError("No AINS Brain API key: pass api_key= or set AINS_BRAIN_API_KEY.")
            self._client = AinsBrain(api_key=key, **({"base_url": self.base_url} if self.base_url else {}))
        return self._client


def _out(answer: dict) -> str:
    return json.dumps(answer, ensure_ascii=False)


# Each _run takes **_ignored: anything else the model sends (a user_id, say) is dropped, never used.

class AinsBrainRetainTool(_AinsBrainTool):
    name: str = "ains_brain_retain"
    description: str = ("Store what the user said as long-term memory, with when it was said. A newer fact about the same "
                        "thing replaces the older one; the older one stays in history.")
    args_schema: type[BaseModel] = RetainInput

    def _run(self, text: str, occurred_at: str | None = None, **_ignored: Any) -> str:
        RetainInput(text=text, occurred_at=occurred_at)
        return _out(self._brain().retain(self.user_id, text, occurred_at=occurred_at, as_user_id=self.as_user_id))


class AinsBrainRecallTool(_AinsBrainTool):
    name: str = "ains_brain_recall"
    description: str = ("Recall facts about the user that answer a question, best match first, each with the sentence it "
                        "came from. Pass as_of to ask what was true on a past date.")
    args_schema: type[BaseModel] = RecallInput

    def _run(self, query: str, as_of: str | None = None, limit: int | None = None, **_ignored: Any) -> str:
        return _out(self._brain().recall(self.user_id, query, as_of=as_of, limit=limit, as_user_id=self.as_user_id))


_CORRECT = ("Correct a recalled fact by its fact_id. kind 'update': it was true and no longer is (kept in history). kind "
            "'never_true': it was never right (hidden everywhere); use only when the user says so themselves. To store the "
            "new value, use ains_brain_retain.")
_CORRECT_UNDER_GRANT = ("Mark a recalled fact, by its fact_id, as no longer true (kind 'update'; kept in history). To store "
                        "the new value, use ains_brain_retain.")


class AinsBrainCorrectTool(_AinsBrainTool):
    name: str = "ains_brain_correct"
    description: str = _CORRECT
    args_schema: type[BaseModel] = CorrectInput

    def model_post_init(self, __context: Any) -> None:
        if self.as_user_id:
            self.args_schema = CorrectUnderGrantInput
            self.description = _CORRECT_UNDER_GRANT
        super().model_post_init(__context)

    def _run(self, fact_id: str, kind: str, note: str | None = None, **_ignored: Any) -> str:
        self.args_schema.model_validate({"fact_id": fact_id, "kind": kind, "note": note})  # never_true under a grant
        return _out(self._brain().correct(self.user_id, fact_id, kind, note=note, as_user_id=self.as_user_id))


class AinsBrainHistoryTool(_AinsBrainTool):
    name: str = "ains_brain_history"
    description: str = ("List every change to one fact, oldest first: recorded, replaced (and by which fact), updated, "
                        "found never true.")
    args_schema: type[BaseModel] = HistoryInput

    def _run(self, fact_id: str, **_ignored: Any) -> str:
        return _out(self._brain().history(self.user_id, fact_id, as_user_id=self.as_user_id))


def ains_brain_tools(user_id: str, **settings: Any) -> list[_AinsBrainTool]:
    """All four tools for one end user, with the same settings (as_user_id, api_key, base_url, client): recall, retain,
    correct, history. Build them per end user. Without client=, they share one client."""
    if settings.get("client") is None:
        settings = {**settings, "client": AinsBrainRecallTool(user_id=user_id, **settings)._brain()}
    return [AinsBrainRecallTool(user_id=user_id, **settings), AinsBrainRetainTool(user_id=user_id, **settings),
            AinsBrainCorrectTool(user_id=user_id, **settings), AinsBrainHistoryTool(user_id=user_id, **settings)]

"""AINS Brain tools for CrewAI: store, recall, correct and trace an end user's facts.

Each tool takes the end user's opaque id (``user_id``) as an argument. The API key comes from ``api_key=`` or the
``AINS_BRAIN_API_KEY`` environment variable; it is never serialized with the tool. Pass ``client=`` to share one
``ains_brain.AinsBrain`` between tools.
"""

from __future__ import annotations

import json
import os
from typing import Any, Literal

from ains_brain import AinsBrain
from crewai.tools import BaseTool, EnvVar
from pydantic import BaseModel, Field, PrivateAttr

_TIME = "Optional ISO-8601 time with a time zone (Z or +hh:mm), e.g. 2026-04-01T09:00:00Z"


class RetainInput(BaseModel):
    user_id: str = Field(..., min_length=1, description="Opaque end-user id (never an email)")
    text: str = Field(..., min_length=1, max_length=32000, description="The user's statement or update, in their words")
    occurred_at: str | None = Field(None, description=f"{_TIME}: when the user said it, if not now")


class RecallInput(BaseModel):
    user_id: str = Field(..., min_length=1, description="Opaque end-user id")
    query: str = Field(..., min_length=1, max_length=1000, description="A plain-words question to answer from memory")
    as_of: str | None = Field(None, description=f"{_TIME}: answer as things stood at this time")
    limit: int = Field(8, ge=1, le=50, description="Most facts to return")


class CorrectInput(BaseModel):
    user_id: str = Field(..., min_length=1, description="Opaque end-user id")
    fact_id: str = Field(..., min_length=1, description="The fact id returned by ains_brain_recall")
    kind: Literal["update", "never_true"] = Field(
        ..., description="update: it was true and no longer is. never_true: it was never right (only when the user says so)")
    note: str | None = Field(None, max_length=2000, description="Why, in a few words")


class HistoryInput(BaseModel):
    user_id: str = Field(..., min_length=1, description="Opaque end-user id")
    fact_id: str = Field(..., min_length=1, description="The fact id returned by ains_brain_recall")


class _AinsBrainTool(BaseTool):
    """Shared settings: where the key comes from, and one client per tool."""

    api_key: str | None = Field(default=None, exclude=True, repr=False,
                                description="AINS Brain API key; default: the AINS_BRAIN_API_KEY environment variable")
    base_url: str | None = Field(default=None, description="API address; default: the client's own")
    as_user_id: str | None = Field(default=None, description="Another end user acting on user_id's memory under a grant")
    client: Any = Field(default=None, exclude=True, repr=False, description="An ains_brain.AinsBrain to use")
    env_vars: list[EnvVar] = Field(default_factory=lambda: [
        EnvVar(name="AINS_BRAIN_API_KEY", description="AINS Brain API key (ainsb_test_… or ainsb_live_…)", required=True),
    ])
    _client: AinsBrain | None = PrivateAttr(default=None)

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


class AinsBrainRetainTool(_AinsBrainTool):
    name: str = "ains_brain_retain"
    description: str = ("Store what the user said as long-term memory, with when it was said. A newer fact about the same "
                        "thing replaces the older one; the older one stays in history.")
    args_schema: type[BaseModel] = RetainInput

    def _run(self, user_id: str, text: str, occurred_at: str | None = None) -> str:
        return _out(self._brain().retain(user_id, text, occurred_at=occurred_at, as_user_id=self.as_user_id))


class AinsBrainRecallTool(_AinsBrainTool):
    name: str = "ains_brain_recall"
    description: str = ("Recall facts about the user that answer a question, best match first, each with the sentence it "
                        "came from. Pass as_of to ask what was true on a past date.")
    args_schema: type[BaseModel] = RecallInput

    def _run(self, user_id: str, query: str, as_of: str | None = None, limit: int = 8) -> str:
        return _out(self._brain().recall(user_id, query, as_of=as_of, limit=limit, as_user_id=self.as_user_id))


class AinsBrainCorrectTool(_AinsBrainTool):
    name: str = "ains_brain_correct"
    description: str = ("Correct a recalled fact by its fact_id. kind 'update': it was true and no longer is (kept in "
                        "history). kind 'never_true': it was never right (hidden everywhere); use only when the user says "
                        "so themselves. To store the new value, use ains_brain_retain.")
    args_schema: type[BaseModel] = CorrectInput

    def _run(self, user_id: str, fact_id: str, kind: str, note: str | None = None) -> str:
        return _out(self._brain().correct(user_id, fact_id, kind, note=note, as_user_id=self.as_user_id))


class AinsBrainHistoryTool(_AinsBrainTool):
    name: str = "ains_brain_history"
    description: str = ("List every change to one fact, oldest first: recorded, replaced (and by which fact), updated, "
                        "found never true.")
    args_schema: type[BaseModel] = HistoryInput

    def _run(self, user_id: str, fact_id: str) -> str:
        return _out(self._brain().history(user_id, fact_id, as_user_id=self.as_user_id))


def ains_brain_tools(**settings: Any) -> list[_AinsBrainTool]:
    """All four tools with the same settings (api_key, base_url, as_user_id, client): recall, retain, correct, history.
    Without client=, they share one client."""
    if settings.get("client") is None:
        probe = AinsBrainRecallTool(**settings)
        settings = {**settings, "client": probe._brain()}
    return [AinsBrainRecallTool(**settings), AinsBrainRetainTool(**settings),
            AinsBrainCorrectTool(**settings), AinsBrainHistoryTool(**settings)]

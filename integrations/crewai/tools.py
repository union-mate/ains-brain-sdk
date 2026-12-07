"""Drop-in AINS Brain BaseTool classes for CrewAI."""

from __future__ import annotations

import json
import os
from typing import Type

from ains_brain import AinsBrain
from pydantic import BaseModel, Field

try:
    from crewai.tools import BaseTool
except ImportError:
    class BaseTool:  # type: ignore[no-redef]
        name: str = ""
        description: str = ""


class RetainInput(BaseModel):
    user_id: str = Field(..., description="Opaque end-user ID (never an email)")
    text: str = Field(..., description="User statement or update to retain")
    occurred_at: str | None = Field(None, description="Optional ISO-8601 timestamp with timezone")


class RecallInput(BaseModel):
    user_id: str = Field(..., description="Opaque end-user ID")
    query: str = Field(..., description="Natural-language question")
    as_of: str | None = Field(None, description="Optional ISO-8601 timestamp with timezone")
    limit: int = Field(8, ge=1, le=50)


class AinsBrainRetainTool(BaseTool):
    name: str = "ains_brain_retain"
    description: str = "Store dated, sourced long-term facts for an end user in AINS Brain."
    args_schema: Type[BaseModel] = RetainInput

    def _run(self, user_id: str, text: str, occurred_at: str | None = None) -> str:
        brain = AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"])
        return json.dumps(brain.retain(user_id, text, occurred_at=occurred_at))


class AinsBrainRecallTool(BaseTool):
    name: str = "ains_brain_recall"
    description: str = "Recall dated facts with verbatim source_text (supports as_of point-in-time queries)."
    args_schema: Type[BaseModel] = RecallInput

    def _run(self, user_id: str, query: str, as_of: str | None = None, limit: int = 8) -> str:
        brain = AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"])
        return json.dumps(brain.recall(user_id, query, as_of=as_of, limit=limit))

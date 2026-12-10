"""AINS Brain function tools for the OpenAI Agents SDK: store, recall, correct and trace one end user's facts.

The end user (``user_id``) and, under a grant, the acting user (``as_user_id``) are fixed when the tools are made, never
chosen by the model: make the tools per end user (``ains_brain_tools(user_id)``). The tool schemas are strict, so the
model cannot add arguments; one it sends anyway (a ``user_id``, say) is dropped. The API key comes from ``api_key=`` or
the ``AINS_BRAIN_API_KEY`` environment variable.
"""

from __future__ import annotations

import json
import os
from typing import Annotated, Any, Literal

from agents import FunctionTool, function_tool
from ains_brain import AinsBrain
from pydantic import AfterValidator, Field

_TIME = "Optional ISO-8601 time with a time zone (Z or +hh:mm), e.g. 2026-04-01T09:00:00Z"
_DEFAULT = object()  # keep the SDK's own failure_error_function


def _max_bytes(limit: int):
    """The API counts these limits in UTF-8 bytes, not characters."""

    def check(value: str | None) -> str | None:
        if value is not None and len(value.encode("utf-8")) > limit:
            raise ValueError(f"At most {limit} bytes of UTF-8.")
        return value

    return AfterValidator(check)


Text = Annotated[str, Field(min_length=1, max_length=32000, description="The user's statement or update, in their words"),
                 _max_bytes(32000)]
OccurredAt = Annotated[str | None, Field(description=f"{_TIME}: when the user said it, if not now")]
Query = Annotated[str, Field(min_length=1, max_length=1000, description="A plain-words question to answer from memory")]
AsOf = Annotated[str | None, Field(description=f"{_TIME}: answer as things stood at this time")]
Limit = Annotated[int | None, Field(ge=1, le=50, description="Most facts to return (default 10)")]
FactId = Annotated[str, Field(min_length=1, description="The fact id returned by recall_facts")]
Kind = Annotated[Literal["update", "never_true"], Field(
    description="update: it was true and no longer is. never_true: it was never right (only when the user says so)")]
KindUnderGrant = Annotated[Literal["update"], Field(description="update: it was true and no longer is")]
Note = Annotated[str | None, Field(max_length=2000, description="Why, in a few words"), _max_bytes(2000)]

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


def _strict_safe(schema: Any) -> Any:
    """The schema the model sees, in the keywords strict mode accepts: no minLength/maxLength, enum for const. The
    length and byte limits stay enforced when the tool runs (the arguments are validated against the full types)."""
    if isinstance(schema, dict):
        out = {k: _strict_safe(v) for k, v in schema.items() if k not in ("minLength", "maxLength")}
        if "const" in out:
            out["enum"] = [out.pop("const")]
        return out
    if isinstance(schema, list):
        return [_strict_safe(v) for v in schema]
    return schema


def ains_brain_tools(user_id: str, *, client: AinsBrain | None = None, api_key: str | None = None,
                     base_url: str | None = None, as_user_id: str | None = None,
                     failure_error_function: Any = _DEFAULT) -> list[FunctionTool]:
    """The four tools for one end user: recall_facts, remember_fact, correct_fact, fact_history.

    ``failure_error_function``: left out, the SDK's default answers the model with a fixed error message; ``None``
    stops the run instead: ``Runner`` raises ``agents.exceptions.UserError`` whose ``__cause__`` is the ``ains-brain``
    client's typed error (for example ``BalanceEmptyError``).
    """
    as_user_id = as_user_id or None
    if not user_id:
        raise ValueError("user_id is required: the opaque id of the end user whose memory the tools use.")
    if client is None:
        key = api_key or os.environ.get("AINS_BRAIN_API_KEY")
        if not key:
            raise ValueError("No AINS Brain API key: pass api_key= or set AINS_BRAIN_API_KEY.")
        client = AinsBrain(api_key=key, **({"base_url": base_url} if base_url else {}))
    brain = client
    opts: dict[str, Any] = {} if failure_error_function is _DEFAULT else {"failure_error_function": failure_error_function}

    @function_tool(name_override="remember_fact", description_override=_RETAIN, use_docstring_info=False, **opts)
    def remember_fact(text: Text, occurred_at: OccurredAt = None) -> str:
        return _out(brain.retain(user_id, text, occurred_at=occurred_at, as_user_id=as_user_id))

    @function_tool(name_override="recall_facts", description_override=_RECALL, use_docstring_info=False, **opts)
    def recall_facts(query: Query, as_of: AsOf = None, limit: Limit = None) -> str:
        return _out(brain.recall(user_id, query, as_of=as_of, limit=limit, as_user_id=as_user_id))

    if as_user_id:
        # Under a grant the API refuses never_true (it stays with the memory's owner), so only update is offered.
        @function_tool(name_override="correct_fact", description_override=_CORRECT_UNDER_GRANT, use_docstring_info=False,
                       **opts)
        def correct_fact(fact_id: FactId, kind: KindUnderGrant, note: Note = None) -> str:
            return _out(brain.correct(user_id, fact_id, kind, note=note, as_user_id=as_user_id))
    else:
        @function_tool(name_override="correct_fact", description_override=_CORRECT, use_docstring_info=False, **opts)
        def correct_fact(fact_id: FactId, kind: Kind, note: Note = None) -> str:  # type: ignore[misc]
            return _out(brain.correct(user_id, fact_id, kind, note=note))

    @function_tool(name_override="fact_history", description_override=_HISTORY, use_docstring_info=False, **opts)
    def fact_history(fact_id: FactId) -> str:
        return _out(brain.history(user_id, fact_id, as_user_id=as_user_id))

    tools = [recall_facts, remember_fact, correct_fact, fact_history]
    for t in tools:
        t.params_json_schema = _strict_safe(t.params_json_schema)
    return tools

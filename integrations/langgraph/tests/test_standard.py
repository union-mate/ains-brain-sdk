"""LangChain's standard tool tests (langchain-tests), run against the fake HTTP layer: no network, no key."""

from __future__ import annotations

from typing import Any

from _fake import fake_brain
from langchain_tests.integration_tests import ToolsIntegrationTests
from langchain_tests.unit_tests import ToolsUnitTests

from langchain_ains_brain import AinsBrainRecallTool, AinsBrainRetainTool


class _Recall:
    @property
    def tool_constructor(self) -> type[AinsBrainRecallTool]:
        return AinsBrainRecallTool

    @property
    def tool_constructor_params(self) -> dict[str, Any]:
        return {"user_id": "u-1", "client": fake_brain()[0]}

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z", "limit": 3}


class TestRecallUnit(_Recall, ToolsUnitTests):
    @property
    def init_from_env_params(self) -> tuple[dict[str, str], dict[str, Any], dict[str, Any]]:
        return {"AINS_BRAIN_API_KEY": "ainsb_test_env"}, {"user_id": "u-1"}, {"user_id": "u-1"}


class TestRecallStandard(_Recall, ToolsIntegrationTests):
    """The standard invoke checks, offline: the client is the fake one."""


class _Retain:
    @property
    def tool_constructor(self) -> type[AinsBrainRetainTool]:
        return AinsBrainRetainTool

    @property
    def tool_constructor_params(self) -> dict[str, Any]:
        return {"user_id": "u-1", "client": fake_brain()[0]}

    @property
    def tool_invoke_params_example(self) -> dict[str, Any]:
        return {"text": "I moved to Tokyo.", "occurred_at": "2026-04-01T09:00:00Z"}


class TestRetainUnit(_Retain, ToolsUnitTests):
    pass


class TestRetainStandard(_Retain, ToolsIntegrationTests):
    pass

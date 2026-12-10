"""The CrewAI tools against a fake HTTP layer (httpx2.MockTransport): no network.

Run: python -m unittest discover -s tests   (or pytest)
"""

from __future__ import annotations

import json
import os
import unittest

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

import httpx2  # noqa: E402
from ains_brain import AinsBrain, NotFoundError  # noqa: E402
from crewai.tools import BaseTool  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from crewai_ains_brain import (  # noqa: E402
    AinsBrainCorrectTool,
    AinsBrainHistoryTool,
    AinsBrainRecallTool,
    AinsBrainRetainTool,
    ains_brain_tools,
)

BASE = "https://api.example.test"
ANSWERS = {
    ("POST", "/v1/memories"): {"user_id": "u-1", "already_stored": False, "facts": [{"id": "fact_1", "fact": "Lives in Tokyo"}],
                               "superseded": [], "units": 5},
    ("POST", "/v1/recall"): {"user_id": "u-1", "facts": [{"id": "fact_1", "fact": "Lives in Tokyo", "source_text": "I moved to Tokyo."}],
                             "units": 3},
    ("POST", "/v1/corrections"): {"user_id": "u-1", "fact_id": "fact_1", "fact": "Lives in Tokyo", "kind": "never_true",
                                  "at": "2026-12-10T00:00:00Z"},
    ("GET", "/v1/users/u-1/history"): {"user_id": "u-1", "fact_id": "fact_1", "changes": [{"kind": "recorded"}]},
}


def fake_brain() -> tuple[AinsBrain, list[dict]]:
    seen: list[dict] = []

    def handler(req: httpx2.Request) -> httpx2.Response:
        raw = req.content
        seen.append({
            "method": req.method,
            "path": req.url.path,
            "query": dict(req.url.params),
            "auth": req.headers.get("authorization"),
            "idem": req.headers.get("idempotency-key"),
            "as_user": req.headers.get("ains-as-user"),
            "body": json.loads(raw) if raw else None,
        })
        answer = ANSWERS.get((req.method, req.url.path))
        if answer is None:
            return httpx2.Response(404, json={"error": {"code": "not_found", "message": "no route"}},
                                   headers={"x-request-id": "req_test"})
        return httpx2.Response(200, json=answer, headers={"x-request-id": "req_test"})

    brain = AinsBrain(api_key="ainsb_test_fake", base_url=BASE, max_retries=0)
    brain._api.set_httpx_client(httpx2.Client(base_url=BASE, transport=httpx2.MockTransport(handler)))
    return brain, seen


class ToolsTest(unittest.TestCase):
    def test_classes_are_crewai_tools_with_names_and_schemas(self):
        brain, _ = fake_brain()
        tools = ains_brain_tools(user_id="u-1", client=brain)
        self.assertEqual([t.name for t in tools],
                         ["ains_brain_recall", "ains_brain_retain", "ains_brain_correct", "ains_brain_history"])
        for t in tools:
            self.assertIsInstance(t, BaseTool)
            self.assertTrue(type(t).__name__.endswith("Tool"))
            self.assertGreater(len(t.description), 20)
            self.assertNotIn("user_id", t.args_schema.model_fields)  # the model never names the end user
            self.assertNotIn("as_user_id", t.args_schema.model_fields)
            self.assertEqual(t.user_id, "u-1")
            self.assertIn("AINS_BRAIN_API_KEY", [v.name for v in t.env_vars])

    def test_user_id_is_required_when_the_tool_is_built(self):
        brain, _ = fake_brain()
        with self.assertRaises(ValidationError):
            AinsBrainRecallTool(client=brain)
        with self.assertRaises(ValidationError):
            AinsBrainRecallTool(user_id="", client=brain)

    def test_a_user_id_the_model_sends_is_ignored(self):
        brain, seen = fake_brain()
        recall, retain, correct, history = ains_brain_tools(user_id="u-1", client=brain)
        recall.run(user_id="u-evil", query="Where do I live?")
        retain.run(user_id="u-evil", text="x")
        correct.run(user_id="u-evil", fact_id="fact_1", kind="update")
        history.run(user_id="u-evil", fact_id="fact_1")
        recall.to_structured_tool().invoke({"user_id": "u-evil", "query": "Where do I live?"})
        self.assertEqual([s["body"]["user_id"] if s["body"] else s["path"] for s in seen],
                         ["u-1", "u-1", "u-1", "/v1/users/u-1/history", "u-1"])

    def test_retain_posts_the_text_with_an_idempotency_key(self):
        brain, seen = fake_brain()
        out = json.loads(AinsBrainRetainTool(user_id="u-1", client=brain).run(text="I moved to Tokyo.",
                                                                              occurred_at="2026-04-01T09:00:00Z"))
        self.assertEqual(out["facts"][0]["id"], "fact_1")
        self.assertEqual(seen[0]["path"], "/v1/memories")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "text": "I moved to Tokyo.", "occurred_at": "2026-04-01T09:00:00Z"})
        self.assertEqual(seen[0]["auth"], "Bearer ainsb_test_fake")
        self.assertTrue(seen[0]["idem"])
        self.assertIsNone(seen[0]["as_user"])

    def test_recall_sends_query_as_of_and_limit(self):
        brain, seen = fake_brain()
        out = json.loads(AinsBrainRecallTool(user_id="u-1", client=brain).run(query="Where do I live?",
                                                                              as_of="2026-01-01T00:00:00Z", limit=3))
        self.assertEqual(out["facts"][0]["source_text"], "I moved to Tokyo.")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z", "limit": 3})

    def test_recall_without_a_limit_leaves_the_apis_default(self):
        brain, seen = fake_brain()
        AinsBrainRecallTool(user_id="u-1", client=brain).run(query="Where do I live?")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "query": "Where do I live?"})

    def test_correct_sends_update_or_never_true(self):
        brain, seen = fake_brain()
        tool = AinsBrainCorrectTool(user_id="u-1", client=brain)
        tool.run(fact_id="fact_1", kind="never_true", note="User says they never lived there.")
        tool.run(fact_id="fact_1", kind="update")
        self.assertEqual(seen[0]["path"], "/v1/corrections")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "never_true",
                                           "note": "User says they never lived there."})
        self.assertEqual(seen[1]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "update"})

    def test_under_a_grant_correct_offers_only_update(self):
        brain, seen = fake_brain()
        granted = AinsBrainCorrectTool(user_id="u-1", as_user_id="u-2", client=brain)
        with self.assertRaises(ValidationError):
            granted.args_schema.model_validate({"fact_id": "f", "kind": "never_true"})
        granted.args_schema.model_validate({"fact_id": "f", "kind": "update"})
        self.assertNotIn("never_true", granted.description)
        own = AinsBrainCorrectTool(user_id="u-1", client=brain)
        own.args_schema.model_validate({"fact_id": "f", "kind": "never_true"})
        self.assertIn("never_true", own.description)
        with self.assertRaises(ValueError):
            granted.run(fact_id="fact_1", kind="never_true")
        self.assertEqual(seen, [])

    def test_history_reads_one_facts_changes(self):
        brain, seen = fake_brain()
        out = json.loads(AinsBrainHistoryTool(user_id="u-1", client=brain).run(fact_id="fact_1"))
        self.assertEqual(out["changes"][0]["kind"], "recorded")
        self.assertEqual((seen[0]["method"], seen[0]["path"], seen[0]["query"]), ("GET", "/v1/users/u-1/history", {"fact_id": "fact_1"}))

    def test_as_user_id_is_sent_on_every_tool(self):
        brain, seen = fake_brain()
        recall, retain, correct, history = ains_brain_tools(user_id="u-1", client=brain, as_user_id="u-2")
        retain.run(text="x")
        recall.run(query="x")
        correct.run(fact_id="fact_1", kind="update")
        history.run(fact_id="fact_1")
        self.assertEqual([s["as_user"] for s in seen], ["u-2"] * 4)

    def test_schemas_refuse_bad_input(self):
        brain, _ = fake_brain()
        recall, retain, correct, _h = ains_brain_tools(user_id="u-1", client=brain)
        with self.assertRaises(ValidationError):
            correct.args_schema.model_validate({"fact_id": "f", "kind": "delete"})
        with self.assertRaises(ValidationError):
            recall.args_schema.model_validate({"query": "q", "limit": 0})
        with self.assertRaises(ValidationError):
            retain.args_schema.model_validate({"text": ""})

    def test_text_and_note_limits_count_utf8_bytes(self):
        brain, _ = fake_brain()
        _r, retain, correct, _h = ains_brain_tools(user_id="u-1", client=brain)
        with self.assertRaises(ValidationError):
            retain.args_schema.model_validate({"text": "日" * 10_700})  # 10,700 characters, 32,100 bytes
        retain.args_schema.model_validate({"text": "日" * 10_666})  # 31,998 bytes
        retain.args_schema.model_validate({"text": "a" * 32_000})
        with self.assertRaises(ValidationError):
            correct.args_schema.model_validate({"fact_id": "f", "kind": "update", "note": "é" * 1_001})  # 2,002 bytes

    def test_results_are_never_cached(self):
        brain, _ = fake_brain()
        for t in ains_brain_tools(user_id="u-1", client=brain):
            self.assertIs(t.cache_function({"query": "x"}, "{}"), False)

    def test_runs_through_crewais_structured_tool_as_an_agent_calls_it(self):
        brain, seen = fake_brain()
        structured = AinsBrainRecallTool(user_id="u-1", client=brain).to_structured_tool()
        out = json.loads(structured.invoke({"query": "Where do I live?"}))
        self.assertEqual(out["facts"][0]["fact"], "Lives in Tokyo")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "query": "Where do I live?"})

    def test_api_errors_are_raised_typed(self):
        brain, _ = fake_brain()
        with self.assertRaises(NotFoundError):
            AinsBrainHistoryTool(user_id="missing", client=brain).run(fact_id="fact_1")

    def test_key_comes_from_argument_or_environment_and_is_never_serialized(self):
        old = os.environ.pop("AINS_BRAIN_API_KEY", None)
        try:
            with self.assertRaisesRegex(ValueError, "AINS_BRAIN_API_KEY"):
                AinsBrainRecallTool(user_id="u-1").run(query="q")
            tool = AinsBrainRecallTool(user_id="u-1", api_key="ainsb_test_secret", base_url=BASE)
            brain = tool._brain()
            self.assertEqual(brain._base, BASE)
            self.assertIs(tool._brain(), brain)  # one client per tool
            self.assertNotIn("api_key", tool.model_dump())  # python mode: crewai 1.0 tools cannot dump to JSON at all
            self.assertNotIn("client", tool.model_dump())
            self.assertNotIn("ainsb_test_secret", repr(tool))
            os.environ["AINS_BRAIN_API_KEY"] = "ainsb_test_env"
            self.assertEqual(AinsBrainRecallTool(user_id="u-1")._brain()._key, "ainsb_test_env")
        finally:
            os.environ.pop("AINS_BRAIN_API_KEY", None)
            if old is not None:
                os.environ["AINS_BRAIN_API_KEY"] = old


if __name__ == "__main__":
    unittest.main()

"""The OpenAI Agents SDK tools against a fake HTTP layer and a scripted model: no network, no key.

Run: python -m pytest tests   (or python -m unittest discover -s tests)
"""

from __future__ import annotations

import asyncio
import json
import os
import unittest

os.environ.setdefault("OPENAI_AGENTS_DISABLE_TRACING", "1")

from _fake import BASE, fake_brain  # noqa: E402
from agents import Agent, FunctionTool, Runner, set_tracing_disabled  # noqa: E402
from agents.items import ModelResponse  # noqa: E402
from agents.models.interface import Model  # noqa: E402
from agents.tool_context import ToolContext  # noqa: E402
from agents.usage import Usage  # noqa: E402
from ains_brain import NotFoundError  # noqa: E402
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText  # noqa: E402

from ains_brain_openai_agents import ains_brain_tools  # noqa: E402

set_tracing_disabled(True)


def invoke(tool: FunctionTool, args: dict) -> str:
    ctx = ToolContext(context=None, tool_name=tool.name, tool_call_id="call_1", tool_arguments=json.dumps(args))
    return asyncio.run(tool.on_invoke_tool(ctx, json.dumps(args)))


def by_name(tools: list[FunctionTool]) -> dict[str, FunctionTool]:
    return {t.name: t for t in tools}


class ToolsTest(unittest.TestCase):
    def test_four_strict_function_tools_without_a_user_argument(self):
        brain, _ = fake_brain()
        tools = ains_brain_tools("u-1", client=brain)
        self.assertEqual([t.name for t in tools], ["recall_facts", "remember_fact", "correct_fact", "fact_history"])
        for t in tools:
            self.assertIsInstance(t, FunctionTool)
            self.assertTrue(t.strict_json_schema)
            self.assertGreater(len(t.description), 20)
            self.assertIs(t.params_json_schema["additionalProperties"], False)
            self.assertNotIn("user_id", t.params_json_schema["properties"])  # the model never names the end user
            self.assertNotIn("as_user_id", t.params_json_schema["properties"])
            # strict mode refuses minLength/maxLength; the limits are enforced when the tool runs instead
            self.assertNotIn("minLength", json.dumps(t.params_json_schema))
            self.assertNotIn("maxLength", json.dumps(t.params_json_schema))
            self.assertNotIn('"const"', json.dumps(t.params_json_schema))

    def test_user_id_and_a_key_are_required_when_the_tools_are_made(self):
        brain, _ = fake_brain()
        with self.assertRaisesRegex(ValueError, "user_id"):
            ains_brain_tools("", client=brain)
        old = os.environ.pop("AINS_BRAIN_API_KEY", None)
        try:
            with self.assertRaisesRegex(ValueError, "AINS_BRAIN_API_KEY"):
                ains_brain_tools("u-1")
            os.environ["AINS_BRAIN_API_KEY"] = "ainsb_test_env"
            ains_brain_tools("u-1", base_url=BASE)
        finally:
            os.environ.pop("AINS_BRAIN_API_KEY", None)
            if old is not None:
                os.environ["AINS_BRAIN_API_KEY"] = old

    def test_a_user_id_the_model_sends_is_ignored(self):
        brain, seen = fake_brain()
        t = by_name(ains_brain_tools("u-1", client=brain))
        invoke(t["recall_facts"], {"user_id": "u-evil", "query": "Where do I live?"})
        invoke(t["remember_fact"], {"user_id": "u-evil", "text": "x"})
        invoke(t["correct_fact"], {"user_id": "u-evil", "fact_id": "fact_1", "kind": "update"})
        invoke(t["fact_history"], {"user_id": "u-evil", "fact_id": "fact_1"})
        self.assertEqual([s["body"]["user_id"] if s["body"] else s["path"] for s in seen],
                         ["u-1", "u-1", "u-1", "/v1/users/u-1/history"])

    def test_remember_fact_posts_the_text_with_an_idempotency_key(self):
        brain, seen = fake_brain()
        out = json.loads(invoke(by_name(ains_brain_tools("u-1", client=brain))["remember_fact"],
                                {"text": "I moved to Tokyo.", "occurred_at": "2026-04-01T09:00:00Z"}))
        self.assertEqual(out["facts"][0]["id"], "fact_1")
        self.assertEqual(seen[0]["path"], "/v1/memories")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "text": "I moved to Tokyo.", "occurred_at": "2026-04-01T09:00:00Z"})
        self.assertEqual(seen[0]["auth"], "Bearer ainsb_test_fake")
        self.assertTrue(seen[0]["idem"])
        self.assertIsNone(seen[0]["as_user"])

    def test_recall_sends_query_as_of_and_limit_and_leaves_out_nulls(self):
        brain, seen = fake_brain()
        recall = by_name(ains_brain_tools("u-1", client=brain))["recall_facts"]
        out = json.loads(invoke(recall, {"query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z", "limit": 3}))
        self.assertEqual(out["facts"][0]["source_text"], "I moved to Tokyo.")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z", "limit": 3})
        invoke(recall, {"query": "Where do I live?", "as_of": None, "limit": None})  # strict mode sends nulls
        self.assertEqual(seen[1]["body"], {"user_id": "u-1", "query": "Where do I live?"})

    def test_correct_sends_update_or_never_true(self):
        brain, seen = fake_brain()
        correct = by_name(ains_brain_tools("u-1", client=brain))["correct_fact"]
        invoke(correct, {"fact_id": "fact_1", "kind": "never_true", "note": "User says they never lived there."})
        invoke(correct, {"fact_id": "fact_1", "kind": "update", "note": None})
        self.assertEqual(seen[0]["path"], "/v1/corrections")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "never_true",
                                           "note": "User says they never lived there."})
        self.assertEqual(seen[1]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "update"})

    def test_under_a_grant_correct_offers_only_update(self):
        brain, seen = fake_brain()
        granted = by_name(ains_brain_tools("u-1", client=brain, as_user_id="u-2", failure_error_function=None))["correct_fact"]
        self.assertNotIn("never_true", json.dumps(granted.params_json_schema))
        self.assertEqual(granted.params_json_schema["properties"]["kind"]["enum"], ["update"])
        self.assertNotIn("never_true", granted.description)
        with self.assertRaises(Exception):
            invoke(granted, {"fact_id": "fact_1", "kind": "never_true"})
        self.assertEqual(seen, [])
        own = by_name(ains_brain_tools("u-1", client=brain))["correct_fact"]
        self.assertIn("never_true", json.dumps(own.params_json_schema))

    def test_history_reads_one_facts_changes(self):
        brain, seen = fake_brain()
        out = json.loads(invoke(by_name(ains_brain_tools("u-1", client=brain))["fact_history"], {"fact_id": "fact_1"}))
        self.assertEqual(out["changes"][0]["kind"], "recorded")
        self.assertEqual((seen[0]["method"], seen[0]["path"], seen[0]["query"]), ("GET", "/v1/users/u-1/history", {"fact_id": "fact_1"}))

    def test_as_user_id_is_sent_on_every_tool(self):
        brain, seen = fake_brain()
        t = by_name(ains_brain_tools("u-1", client=brain, as_user_id="u-2"))
        invoke(t["remember_fact"], {"text": "x"})
        invoke(t["recall_facts"], {"query": "x"})
        invoke(t["correct_fact"], {"fact_id": "fact_1", "kind": "update"})
        invoke(t["fact_history"], {"fact_id": "fact_1"})
        self.assertEqual([s["as_user"] for s in seen], ["u-2"] * 4)

    def test_bad_input_is_refused_before_any_call(self):
        brain, seen = fake_brain()
        t = by_name(ains_brain_tools("u-1", client=brain, failure_error_function=None))
        for name, args in [("correct_fact", {"fact_id": "f", "kind": "delete"}), ("recall_facts", {"query": "q", "limit": 0}),
                           ("remember_fact", {"text": ""}), ("remember_fact", {"text": "日" * 10_700}),  # 32,100 bytes
                           ("correct_fact", {"fact_id": "f", "kind": "update", "note": "é" * 1_001})]:  # 2,002 bytes
            with self.assertRaises(Exception, msg=name):
                invoke(t[name], args)
        self.assertEqual(seen, [])
        invoke(t["remember_fact"], {"text": "日" * 10_666})  # 31,998 bytes: accepted
        self.assertEqual(len(seen), 1)

    def test_errors_reach_the_model_as_a_fixed_message_or_your_code_typed(self):
        brain, _ = fake_brain()
        quiet = by_name(ains_brain_tools("missing", client=brain))["fact_history"]
        self.assertIn("error", invoke(quiet, {"fact_id": "fact_1"}).lower())
        loud = by_name(ains_brain_tools("missing", client=brain, failure_error_function=None))["fact_history"]
        with self.assertRaises(NotFoundError):
            invoke(loud, {"fact_id": "fact_1"})


class ScriptedModel(Model):
    """Answers with the given output items, one list per turn."""

    def __init__(self, turns):
        self.turns = list(turns)

    async def get_response(self, *args, **kwargs) -> ModelResponse:
        return ModelResponse(output=self.turns.pop(0), usage=Usage(), response_id=None)

    def stream_response(self, *args, **kwargs):
        raise NotImplementedError


class AgentTest(unittest.TestCase):
    def test_a_run_calls_the_tools_for_the_bound_user_only(self):
        brain, seen = fake_brain()
        reply = ResponseOutputMessage(id="m1", type="message", role="assistant", status="completed",
                                      content=[ResponseOutputText(type="output_text", text="You live in Tokyo.", annotations=[])])
        model = ScriptedModel([
            [ResponseFunctionToolCall(type="function_call", call_id="c1", name="remember_fact",
                                      arguments=json.dumps({"text": "I moved to Tokyo.", "occurred_at": None})),
             ResponseFunctionToolCall(type="function_call", call_id="c2", name="recall_facts",
                                      arguments=json.dumps({"query": "Where do I live?", "as_of": None, "limit": None,
                                                            "user_id": "u-evil"}))],
            [reply],
        ])
        agent = Agent(name="Concierge", instructions="Use memory.", model=model, tools=ains_brain_tools("u-1", client=brain))
        result = Runner.run_sync(agent, "I moved to Tokyo. Where do I live?")
        self.assertEqual(result.final_output, "You live in Tokyo.")
        self.assertEqual(sorted((s["path"], s["body"]["user_id"]) for s in seen),
                         [("/v1/memories", "u-1"), ("/v1/recall", "u-1")])

    def test_errors_inside_a_run_reach_the_model_or_stop_the_run_with_the_typed_cause(self):
        from agents.exceptions import UserError

        def call_history():
            return ScriptedModel([
                [ResponseFunctionToolCall(type="function_call", call_id="c1", name="fact_history",
                                          arguments=json.dumps({"fact_id": "fact_1"}))],
                [ResponseOutputMessage(id="m1", type="message", role="assistant", status="completed",
                                       content=[ResponseOutputText(type="output_text", text="Sorry.", annotations=[])])],
            ])

        brain, _ = fake_brain()
        quiet = Agent(name="A", model=call_history(), tools=ains_brain_tools("missing", client=brain))
        result = Runner.run_sync(quiet, "History?")
        outputs = [i.output for i in result.new_items if getattr(i, "type", "") == "tool_call_output_item"]
        self.assertEqual(len(outputs), 1)
        self.assertIn("error", str(outputs[0]).lower())
        loud = Agent(name="A", model=call_history(),
                     tools=ains_brain_tools("missing", client=brain, failure_error_function=None))
        with self.assertRaises(UserError) as caught:
            Runner.run_sync(loud, "History?")
        self.assertIsInstance(caught.exception.__cause__, NotFoundError)

    def test_an_empty_as_user_id_means_no_grant_and_no_header(self):
        brain, seen = fake_brain()
        t = by_name(ains_brain_tools("u-1", client=brain, as_user_id=""))
        self.assertIn("never_true", json.dumps(t["correct_fact"].params_json_schema))
        invoke(t["recall_facts"], {"query": "x"})
        self.assertIsNone(seen[0]["as_user"])


if __name__ == "__main__":
    unittest.main()

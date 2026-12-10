"""The LlamaIndex tool spec against a fake HTTP layer and a scripted model: no network, no key.

Run: python -m pytest tests   (or python -m unittest discover -s tests)
"""

from __future__ import annotations

import asyncio
import json
import os
import unittest

from _fake import BASE, fake_brain
from ains_brain import NotFoundError
from llama_index.core.tools import FunctionTool
from llama_index.core.tools.tool_spec.base import BaseToolSpec
from pydantic import ValidationError

from llama_index.tools.ains_brain import AinsBrainToolSpec


def tools(spec: AinsBrainToolSpec) -> dict[str, FunctionTool]:
    return {t.metadata.name: t for t in spec.to_tool_list()}


class ToolSpecTest(unittest.TestCase):
    def test_a_tool_spec_with_four_tools_and_full_schemas(self):
        brain, _ = fake_brain()
        spec = AinsBrainToolSpec("u-1", client=brain)
        self.assertIsInstance(spec, BaseToolSpec)
        tool_list = spec.to_tool_list()
        self.assertEqual([t.metadata.name for t in tool_list], ["recall_facts", "remember_fact", "correct_fact", "fact_history"])
        for t in tool_list:
            self.assertIsInstance(t, FunctionTool)
            self.assertGreater(len(t.metadata.description), 20)
            props = t.metadata.get_parameters_dict()["properties"]
            self.assertNotIn("user_id", props)  # the model never names the end user
            self.assertNotIn("as_user_id", props)
        recall = tools(spec)["recall_facts"].metadata.get_parameters_dict()["properties"]
        self.assertEqual((recall["query"]["maxLength"], recall["limit"]["anyOf"][0]["maximum"]), (1000, 50))
        self.assertEqual(tools(spec)["recall_facts"].metadata.to_openai_tool()["function"]["name"], "recall_facts")

    def test_user_id_and_a_key_are_required_when_the_spec_is_made(self):
        brain, _ = fake_brain()
        with self.assertRaisesRegex(ValueError, "user_id"):
            AinsBrainToolSpec("", client=brain)
        old = os.environ.pop("AINS_BRAIN_API_KEY", None)
        try:
            with self.assertRaisesRegex(ValueError, "AINS_BRAIN_API_KEY"):
                AinsBrainToolSpec("u-1")
            spec = AinsBrainToolSpec("u-1", api_key="ainsb_test_secret", base_url=BASE)
            self.assertEqual(spec._brain._base, BASE)
            self.assertNotIn("ainsb_test_secret", repr(spec))
            os.environ["AINS_BRAIN_API_KEY"] = "ainsb_test_env"
            self.assertEqual(AinsBrainToolSpec("u-1")._brain._key, "ainsb_test_env")
        finally:
            os.environ.pop("AINS_BRAIN_API_KEY", None)
            if old is not None:
                os.environ["AINS_BRAIN_API_KEY"] = old

    def test_a_user_id_the_model_sends_is_ignored(self):
        brain, seen = fake_brain()
        t = tools(AinsBrainToolSpec("u-1", client=brain))
        t["recall_facts"].call(user_id="u-evil", query="Where do I live?")
        t["remember_fact"].call(user_id="u-evil", text="x")
        t["correct_fact"].call(user_id="u-evil", fact_id="fact_1", kind="update")
        t["fact_history"].call(user_id="u-evil", fact_id="fact_1")
        self.assertEqual([s["body"]["user_id"] if s["body"] else s["path"] for s in seen],
                         ["u-1", "u-1", "u-1", "/v1/users/u-1/history"])

    def test_remember_fact_posts_the_text_with_an_idempotency_key(self):
        brain, seen = fake_brain()
        out = tools(AinsBrainToolSpec("u-1", client=brain))["remember_fact"].call(text="I moved to Tokyo.",
                                                                                  occurred_at="2026-04-01T09:00:00Z")
        self.assertEqual(json.loads(out.content)["facts"][0]["id"], "fact_1")
        self.assertEqual(seen[0]["path"], "/v1/memories")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "text": "I moved to Tokyo.", "occurred_at": "2026-04-01T09:00:00Z"})
        self.assertEqual(seen[0]["auth"], "Bearer ainsb_test_fake")
        self.assertTrue(seen[0]["idem"])
        self.assertIsNone(seen[0]["as_user"])

    def test_recall_sends_query_as_of_and_limit_and_leaves_out_the_rest(self):
        brain, seen = fake_brain()
        recall = tools(AinsBrainToolSpec("u-1", client=brain))["recall_facts"]
        out = recall.call(query="Where do I live?", as_of="2026-01-01T00:00:00Z", limit=3)
        self.assertEqual(json.loads(out.content)["facts"][0]["source_text"], "I moved to Tokyo.")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z", "limit": 3})
        recall.call(query="Where do I live?")
        self.assertEqual(seen[1]["body"], {"user_id": "u-1", "query": "Where do I live?"})

    def test_correct_sends_update_or_never_true(self):
        brain, seen = fake_brain()
        correct = tools(AinsBrainToolSpec("u-1", client=brain))["correct_fact"]
        correct.call(fact_id="fact_1", kind="never_true", note="User says they never lived there.")
        correct.call(fact_id="fact_1", kind="update")
        self.assertEqual(seen[0]["path"], "/v1/corrections")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "never_true",
                                           "note": "User says they never lived there."})
        self.assertEqual(seen[1]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "update"})

    def test_under_a_grant_correct_offers_only_update(self):
        brain, seen = fake_brain()
        granted = tools(AinsBrainToolSpec("u-1", client=brain, as_user_id="u-2"))["correct_fact"]
        self.assertNotIn("never_true", json.dumps(granted.metadata.get_parameters_dict()))
        self.assertNotIn("never_true", granted.metadata.description)
        with self.assertRaises(ValidationError):
            granted.call(fact_id="fact_1", kind="never_true")
        self.assertEqual(seen, [])
        own = tools(AinsBrainToolSpec("u-1", client=brain))["correct_fact"]
        self.assertIn("never_true", own.metadata.description)

    def test_history_reads_one_facts_changes(self):
        brain, seen = fake_brain()
        out = tools(AinsBrainToolSpec("u-1", client=brain))["fact_history"].call(fact_id="fact_1")
        self.assertEqual(json.loads(out.content)["changes"][0]["kind"], "recorded")
        self.assertEqual((seen[0]["method"], seen[0]["path"], seen[0]["query"]), ("GET", "/v1/users/u-1/history", {"fact_id": "fact_1"}))

    def test_as_user_id_is_sent_on_every_tool(self):
        brain, seen = fake_brain()
        t = tools(AinsBrainToolSpec("u-1", client=brain, as_user_id="u-2"))
        t["remember_fact"].call(text="x")
        t["recall_facts"].call(query="x")
        t["correct_fact"].call(fact_id="fact_1", kind="update")
        t["fact_history"].call(fact_id="fact_1")
        self.assertEqual([s["as_user"] for s in seen], ["u-2"] * 4)

    def test_bad_input_is_refused_before_any_call(self):
        brain, seen = fake_brain()
        t = tools(AinsBrainToolSpec("u-1", client=brain))
        for name, args in [("correct_fact", {"fact_id": "f", "kind": "delete"}), ("recall_facts", {"query": "q", "limit": 0}),
                           ("remember_fact", {"text": ""}), ("remember_fact", {"text": "日" * 10_700}),  # 32,100 bytes
                           ("correct_fact", {"fact_id": "f", "kind": "update", "note": "é" * 1_001}),  # 2,002 bytes
                           ("fact_history", {"fact_id": ""})]:
            with self.assertRaises(ValidationError, msg=name):
                t[name].call(**args)
        self.assertEqual(seen, [])
        t["remember_fact"].call(text="日" * 10_666)  # 31,998 bytes: accepted
        self.assertEqual(len(seen), 1)

    def test_async_call_works(self):
        brain, seen = fake_brain()
        out = asyncio.run(tools(AinsBrainToolSpec("u-1", client=brain))["recall_facts"].acall(query="Where do I live?"))
        self.assertEqual(json.loads(out.content)["facts"][0]["id"], "fact_1")
        self.assertEqual(seen[0]["body"]["user_id"], "u-1")

    def test_api_errors_are_raised_typed(self):
        brain, _ = fake_brain()
        with self.assertRaises(NotFoundError):
            tools(AinsBrainToolSpec("missing", client=brain))["fact_history"].call(fact_id="fact_1")

    def test_an_empty_as_user_id_means_no_grant_and_no_header(self):
        brain, seen = fake_brain()
        t = tools(AinsBrainToolSpec("u-1", client=brain, as_user_id=""))
        self.assertIn("never_true", t["correct_fact"].metadata.description)
        t["recall_facts"].call(query="x")
        self.assertIsNone(seen[0]["as_user"])


class AgentTest(unittest.TestCase):
    def test_a_function_agent_runs_the_tools_for_the_bound_user_only(self):
        from llama_index.core.agent.workflow import FunctionAgent
        from llama_index.core.base.llms.types import ChatMessage, MessageRole
        from llama_index.core.llms.mock import MockFunctionCallingLLM
        from llama_index.core.tools import ToolSelection

        def script(messages, **kwargs):
            if any(m.role == MessageRole.TOOL for m in messages):
                return ChatMessage(role="assistant", content="You live in Tokyo.")
            call = ToolSelection(tool_id="c1", tool_name="recall_facts",
                                 tool_kwargs={"query": "Where do I live?", "user_id": "u-evil"})
            return ChatMessage(role="assistant", content="", additional_kwargs={"tool_calls": [call]})

        brain, seen = fake_brain()
        agent = FunctionAgent(tools=AinsBrainToolSpec("u-1", client=brain).to_tool_list(),
                              llm=MockFunctionCallingLLM(response_generator=script))

        async def go():
            return await agent.run("Where do I live?")

        result = asyncio.run(go())
        self.assertIn("Tokyo", str(result))
        self.assertEqual([(s["path"], s["body"]["user_id"]) for s in seen], [("/v1/recall", "u-1")])


if __name__ == "__main__":
    unittest.main()

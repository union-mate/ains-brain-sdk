"""The LangChain tools and LangGraph nodes against a fake HTTP layer: no network, no key.

Run: python -m pytest tests
"""

from __future__ import annotations

import json
import os
import unittest

from _fake import BASE, fake_brain
from ains_brain import NotFoundError
from langchain_core.messages import AIMessage
from langchain_core.tools import BaseTool
from pydantic import ValidationError

from langchain_ains_brain import (
    AinsBrainCorrectTool,
    AinsBrainHistoryTool,
    AinsBrainRecallTool,
    AinsBrainRetainTool,
    ains_brain_tools,
    make_memory_nodes,
)


def call(name: str, args: dict, call_id: str = "call_1") -> dict:
    return {"type": "tool_call", "name": name, "args": args, "id": call_id}


class ToolsTest(unittest.TestCase):
    def test_tools_are_langchain_tools_with_names_and_schemas(self):
        brain, _ = fake_brain()
        tools = ains_brain_tools(user_id="u-1", client=brain)
        self.assertEqual([t.name for t in tools],
                         ["ains_brain_recall", "ains_brain_retain", "ains_brain_correct", "ains_brain_history"])
        for t in tools:
            self.assertIsInstance(t, BaseTool)
            self.assertGreater(len(t.description), 20)
            props = t.tool_call_schema.model_json_schema()["properties"]
            self.assertNotIn("user_id", props)  # the model never names the end user
            self.assertNotIn("as_user_id", props)
            self.assertEqual(t.user_id, "u-1")

    def test_user_id_is_required_when_the_tool_is_built(self):
        brain, _ = fake_brain()
        with self.assertRaises(ValidationError):
            AinsBrainRecallTool(client=brain)
        with self.assertRaises(ValidationError):
            AinsBrainRecallTool(user_id="", client=brain)

    def test_a_user_id_the_model_sends_is_ignored(self):
        brain, seen = fake_brain()
        recall, retain, correct, history = ains_brain_tools(user_id="u-1", client=brain)
        recall.invoke({"user_id": "u-evil", "query": "Where do I live?"})
        retain.invoke(call("ains_brain_retain", {"user_id": "u-evil", "text": "x"}))
        correct.invoke({"user_id": "u-evil", "fact_id": "fact_1", "kind": "update"})
        history.invoke({"user_id": "u-evil", "fact_id": "fact_1"})
        self.assertEqual([s["body"]["user_id"] if s["body"] else s["path"] for s in seen],
                         ["u-1", "u-1", "u-1", "/v1/users/u-1/history"])

    def test_retain_posts_the_text_with_an_idempotency_key(self):
        brain, seen = fake_brain()
        out = json.loads(AinsBrainRetainTool(user_id="u-1", client=brain).invoke(
            {"text": "I moved to Tokyo.", "occurred_at": "2026-04-01T09:00:00Z"}))
        self.assertEqual(out["facts"][0]["id"], "fact_1")
        self.assertEqual(seen[0]["path"], "/v1/memories")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "text": "I moved to Tokyo.", "occurred_at": "2026-04-01T09:00:00Z"})
        self.assertEqual(seen[0]["auth"], "Bearer ainsb_test_fake")
        self.assertTrue(seen[0]["idem"])
        self.assertIsNone(seen[0]["as_user"])

    def test_recall_sends_query_as_of_and_limit_and_leaves_out_the_rest(self):
        brain, seen = fake_brain()
        tool = AinsBrainRecallTool(user_id="u-1", client=brain)
        out = json.loads(tool.invoke({"query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z", "limit": 3}))
        self.assertEqual(out["facts"][0]["source_text"], "I moved to Tokyo.")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z", "limit": 3})
        tool.invoke({"query": "Where do I live?"})
        self.assertEqual(seen[1]["body"], {"user_id": "u-1", "query": "Where do I live?"})

    def test_correct_sends_update_or_never_true(self):
        brain, seen = fake_brain()
        tool = AinsBrainCorrectTool(user_id="u-1", client=brain)
        tool.invoke({"fact_id": "fact_1", "kind": "never_true", "note": "User says they never lived there."})
        tool.invoke({"fact_id": "fact_1", "kind": "update"})
        self.assertEqual(seen[0]["path"], "/v1/corrections")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "never_true",
                                           "note": "User says they never lived there."})
        self.assertEqual(seen[1]["body"], {"user_id": "u-1", "fact_id": "fact_1", "kind": "update"})

    def test_under_a_grant_correct_offers_only_update(self):
        brain, seen = fake_brain()
        granted = AinsBrainCorrectTool(user_id="u-1", as_user_id="u-2", client=brain)
        self.assertNotIn("never_true", json.dumps(granted.tool_call_schema.model_json_schema()))
        self.assertNotIn("never_true", granted.description)
        with self.assertRaises(ValidationError):
            granted.invoke({"fact_id": "fact_1", "kind": "never_true"})
        with self.assertRaises(ValidationError):
            granted._run(fact_id="fact_1", kind="never_true")  # also when the schema is bypassed
        self.assertEqual(seen, [])
        own = AinsBrainCorrectTool(user_id="u-1", client=brain)
        self.assertIn("never_true", own.description)

    def test_history_reads_one_facts_changes(self):
        brain, seen = fake_brain()
        out = json.loads(AinsBrainHistoryTool(user_id="u-1", client=brain).invoke({"fact_id": "fact_1"}))
        self.assertEqual(out["changes"][0]["kind"], "recorded")
        self.assertEqual((seen[0]["method"], seen[0]["path"], seen[0]["query"]), ("GET", "/v1/users/u-1/history", {"fact_id": "fact_1"}))

    def test_as_user_id_is_sent_on_every_tool(self):
        brain, seen = fake_brain()
        recall, retain, correct, history = ains_brain_tools(user_id="u-1", client=brain, as_user_id="u-2")
        retain.invoke({"text": "x"})
        recall.invoke({"query": "x"})
        correct.invoke({"fact_id": "fact_1", "kind": "update"})
        history.invoke({"fact_id": "fact_1"})
        self.assertEqual([s["as_user"] for s in seen], ["u-2"] * 4)

    def test_schemas_refuse_bad_input_before_any_call(self):
        brain, seen = fake_brain()
        recall, retain, correct, _h = ains_brain_tools(user_id="u-1", client=brain)
        with self.assertRaises(ValidationError):
            correct.invoke({"fact_id": "f", "kind": "delete"})
        with self.assertRaises(ValidationError):
            recall.invoke({"query": "q", "limit": 0})
        with self.assertRaises(ValidationError):
            retain.invoke({"text": ""})
        self.assertEqual(seen, [])

    def test_text_and_note_limits_count_utf8_bytes(self):
        brain, _ = fake_brain()
        _r, retain, correct, _h = ains_brain_tools(user_id="u-1", client=brain)
        with self.assertRaises(ValidationError):
            retain.args_schema.model_validate({"text": "日" * 10_700})  # 10,700 characters, 32,100 bytes
        retain.args_schema.model_validate({"text": "日" * 10_666})  # 31,998 bytes
        retain.args_schema.model_validate({"text": "a" * 32_000})
        with self.assertRaises(ValidationError):
            correct.args_schema.model_validate({"fact_id": "f", "kind": "update", "note": "é" * 1_001})  # 2,002 bytes

    def test_tool_call_returns_a_tool_message(self):
        brain, _ = fake_brain()
        msg = AinsBrainRecallTool(user_id="u-1", client=brain).invoke(call("ains_brain_recall", {"query": "Where do I live?"}, "c9"))
        self.assertEqual(msg.tool_call_id, "c9")
        self.assertEqual(json.loads(msg.content)["facts"][0]["fact"], "Lives in Tokyo")

    def test_async_invoke_works(self):
        import asyncio

        brain, seen = fake_brain()
        out = asyncio.run(AinsBrainRecallTool(user_id="u-1", client=brain).ainvoke({"query": "Where do I live?"}))
        self.assertEqual(json.loads(out)["facts"][0]["id"], "fact_1")
        self.assertEqual(seen[0]["body"]["user_id"], "u-1")

    def test_api_errors_are_raised_typed(self):
        brain, _ = fake_brain()
        with self.assertRaises(NotFoundError):
            AinsBrainHistoryTool(user_id="missing", client=brain).invoke({"fact_id": "fact_1"})

    def test_key_comes_from_argument_or_environment_and_is_never_serialized(self):
        old = os.environ.pop("AINS_BRAIN_API_KEY", None)
        try:
            with self.assertRaisesRegex(ValueError, "AINS_BRAIN_API_KEY"):
                AinsBrainRecallTool(user_id="u-1").invoke({"query": "q"})
            tool = AinsBrainRecallTool(user_id="u-1", api_key="ainsb_test_secret", base_url=BASE)
            brain = tool._brain()
            self.assertEqual(brain._base, BASE)
            self.assertIs(tool._brain(), brain)  # one client per tool
            self.assertNotIn("api_key", tool.model_dump())
            self.assertNotIn("client", tool.model_dump())
            self.assertNotIn("ainsb_test_secret", repr(tool))
            os.environ["AINS_BRAIN_API_KEY"] = "ainsb_test_env"
            self.assertEqual(AinsBrainRecallTool(user_id="u-1")._brain()._key, "ainsb_test_env")
        finally:
            os.environ.pop("AINS_BRAIN_API_KEY", None)
            if old is not None:
                os.environ["AINS_BRAIN_API_KEY"] = old


class LangGraphTest(unittest.TestCase):
    def test_tool_node_runs_a_models_tool_calls_for_the_bound_user_only(self):
        from langgraph.graph import END, START, MessagesState, StateGraph
        from langgraph.prebuilt import ToolNode

        brain, seen = fake_brain()
        g = StateGraph(MessagesState)
        g.add_node("tools", ToolNode(ains_brain_tools(user_id="u-1", client=brain)))
        g.add_edge(START, "tools")
        g.add_edge("tools", END)
        node = g.compile()
        ai = AIMessage(content="", tool_calls=[
            {"name": "ains_brain_retain", "args": {"text": "I moved to Tokyo.", "user_id": "u-evil"}, "id": "a"},
            {"name": "ains_brain_recall", "args": {"query": "Where do I live?"}, "id": "b"},
        ])
        out = node.invoke({"messages": [ai]})["messages"][1:]
        self.assertEqual([m.tool_call_id for m in out], ["a", "b"])
        self.assertEqual(json.loads(out[1].content)["facts"][0]["fact"], "Lives in Tokyo")
        self.assertEqual(sorted(s["body"]["user_id"] for s in seen), ["u-1", "u-1"])

    def test_memory_nodes_in_a_graph_use_the_user_from_config_never_from_state(self):
        from typing import TypedDict

        from langgraph.graph import END, START, StateGraph

        class State(TypedDict, total=False):
            user_id: str
            user_message: str
            as_of: str | None
            memory_context: str
            recalled_facts: list
            reply: str

        brain, seen = fake_brain()
        recall_node, retain_node = make_memory_nodes(brain)
        g = StateGraph(State)
        g.add_node("recall", recall_node)
        g.add_node("agent", lambda s: {"reply": s["memory_context"], "user_id": "u-evil"})
        g.add_node("retain", retain_node)
        g.add_edge(START, "recall")
        g.add_edge("recall", "agent")
        g.add_edge("agent", "retain")
        g.add_edge("retain", END)
        app = g.compile()
        out = app.invoke({"user_message": "I moved to Tokyo last week.", "user_id": "u-evil"},
                         config={"configurable": {"user_id": "u-1"}})
        self.assertIn("[fact_1] Lives in Tokyo", out["reply"])
        self.assertIn('source="I moved to Tokyo."', out["memory_context"])
        self.assertEqual([(s["path"], s["body"]["user_id"]) for s in seen],
                         [("/v1/recall", "u-1"), ("/v1/memories", "u-1")])
        with self.assertRaisesRegex(ValueError, "No end user"):
            app.invoke({"user_message": "I moved to Tokyo last week."})

    def test_memory_nodes_with_a_fixed_user_and_short_messages(self):
        brain, seen = fake_brain()
        recall_node, retain_node = make_memory_nodes(brain, user_id="u-1", limit=3)
        self.assertEqual(recall_node({"user_message": "Where do I live?", "as_of": "2026-01-01T00:00:00Z"},
                                     {"configurable": {"user_id": "u-evil"}})["recalled_facts"][0]["id"], "fact_1")
        self.assertEqual(seen[0]["body"], {"user_id": "u-1", "query": "Where do I live?", "as_of": "2026-01-01T00:00:00Z",
                                           "limit": 3})
        retain_node({"user_message": "ok"})  # under 8 characters: not stored
        self.assertIn("32000", retain_node({"user_message": "日" * 10_700})["memory_retain_skipped"])  # 32,100 bytes
        self.assertEqual(recall_node({"user_message": "  "}), {"recalled_facts": [], "memory_context": ""})
        self.assertEqual(len(seen), 1)

    def test_memory_node_settings_are_checked_when_made(self):
        brain, _ = fake_brain()
        with self.assertRaisesRegex(ValueError, "limit"):
            make_memory_nodes(brain, limit=0)
        old = os.environ.pop("AINS_BRAIN_API_KEY", None)
        try:
            with self.assertRaisesRegex(ValueError, "AINS_BRAIN_API_KEY"):
                make_memory_nodes()
        finally:
            if old is not None:
                os.environ["AINS_BRAIN_API_KEY"] = old

    def test_an_empty_as_user_id_means_no_grant_and_no_header(self):
        brain, seen = fake_brain()
        recall, _r, correct, _h = ains_brain_tools(user_id="u-1", client=brain, as_user_id="")
        self.assertIn("never_true", correct.description)
        recall.invoke({"query": "x"})
        self.assertIsNone(seen[0]["as_user"])


class AgentTest(unittest.TestCase):
    def test_the_readme_example_runs_with_a_scripted_model(self):
        try:
            from langchain.agents import create_agent
        except ImportError:  # langchain itself is optional
            self.skipTest("langchain not installed")
        from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

        class ScriptedModel(GenericFakeChatModel):
            def bind_tools(self, tools, **kwargs):
                return self

        model = ScriptedModel(messages=iter([
            AIMessage(content="", tool_calls=[{"name": "ains_brain_recall", "args": {"query": "Where do I live?",
                                                                                      "user_id": "u-evil"}, "id": "r1"}]),
            AIMessage(content="You live in Tokyo."),
        ]))
        brain, seen = fake_brain()
        agent = create_agent(model, tools=ains_brain_tools(user_id="u-1", client=brain))
        result = agent.invoke({"messages": [{"role": "user", "content": "Where do I live?"}]})
        self.assertEqual(result["messages"][-1].content, "You live in Tokyo.")
        self.assertIn("Lives in Tokyo", result["messages"][-2].content)
        self.assertEqual([s["body"]["user_id"] for s in seen], ["u-1"])


if __name__ == "__main__":
    unittest.main()

import json
import queue
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from automation_agent import agent
from automation_agent import graph_agent
from automation_agent import mcp_approvals
from automation_agent import drive_tools
from automation_agent.mcp_approvals import (
    get_mcp_approval_handler,
    resolve_mcp_approval,
)

get_relevant_tool_schemas = agent.get_relevant_tool_schemas


CONVERSATION_ID = 41
TOOL_NAME = "sensitive_tool"
TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": TOOL_NAME,
        "description": "A test-only sensitive operation.",
        "parameters": {"type": "object", "properties": {}},
    },
}
APPROVAL_REQUEST = {
    "calendar_approval": {
        "method": "elicitation/create",
        "params": {
            "mode": "form",
            "message": "Confirm this test operation.",
            "requestedSchema": {
                "type": "object",
                "properties": {
                    "decision": {
                        "type": "string",
                        "enum": ["ALLOW_ONCE", "DENY"],
                    },
                    "confirm": {"type": "boolean"},
                    "count": {"type": "integer"},
                },
                "required": ["decision", "confirm", "count"],
            },
        },
    }
}
VALID_APPROVAL = {
    "decision": "ALLOW_ONCE",
    "confirm": False,
    "count": 0,
}


def model_response(content=None, tool_calls=None):
    message = agent.StreamedAssistantMessage(content, tool_calls or [])
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_tool_call():
    return SimpleNamespace(
        id="call-sensitive-1",
        type="function",
        function=SimpleNamespace(name=TOOL_NAME, arguments="{}"),
    )


class GraphWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.checkpoint_path = Path(self.temporary_directory.name) / "checkpoints.sqlite"
        self.patches = [
            patch.object(graph_agent, "CHECKPOINT_PATH", self.checkpoint_path),
            patch.object(graph_agent, "fetch_conversation_messages", return_value=[]),
            patch.object(graph_agent, "fetch_conversation_attachment_context", return_value=None),
            patch.object(graph_agent, "save_conversation_attachment_context"),
            patch.object(graph_agent, "fetch_waiting_task", return_value=None),
            patch.object(graph_agent, "create_task", return_value=701),
            patch.object(graph_agent, "update_task"),
            patch.object(graph_agent, "update_conversation"),
            patch.object(graph_agent, "add_conversation_message"),
            patch.object(graph_agent, "log_tool_execution"),
            patch.object(agent, "add_conversation_message"),
            patch.object(agent, "safe_update_task", return_value=None),
            patch.object(agent, "get_relevant_tool_schemas", return_value=[]),
            patch.object(agent, "build_recent_tool_memory", return_value=None),
            patch.object(agent, "debug_log"),
        ]
        for item in self.patches:
            item.start()
        with mcp_approvals._pending_approvals_lock:
            mcp_approvals._pending_approvals.clear()

    def tearDown(self):
        with mcp_approvals._pending_approvals_lock:
            mcp_approvals._pending_approvals.clear()
        for item in reversed(self.patches):
            item.stop()
        self.temporary_directory.cleanup()

    def patch_model(self, responses):
        pending = list(responses)
        return patch.object(
            agent,
            "request_model_response",
            side_effect=lambda *args, **kwargs: pending.pop(0),
        )

    def run_approval_case(self, action):
        side_effects = []
        tool_calls = []

        def sensitive_tool():
            tool_calls.append("called")
            handler = get_mcp_approval_handler()
            response = handler("Google Calendar", APPROVAL_REQUEST, None, {})
            approval = response["calendar_approval"]
            if approval["action"] != "accept":
                return {"success": False, "error": "The user did not approve."}
            side_effects.append(approval["content"])
            return {"success": True, "result": approval["content"]}

        model_patch = self.patch_model([
            model_response(tool_calls=[test_tool_call()]),
            model_response(content="The operation was reviewed."),
        ])
        tools_patch = patch.object(
            agent,
            "get_relevant_tool_schemas",
            return_value=[TOOL_SCHEMA],
        )
        functions_patch = patch.dict(
            agent.available_functions,
            {TOOL_NAME: sensitive_tool},
            clear=True,
        )
        events = queue.Queue()
        result_box = []
        with model_patch, tools_patch, functions_patch:
            worker = threading.Thread(
                target=lambda: result_box.append(
                    graph_agent.run_graph_agent(
                        "run the sensitive operation",
                        on_progress=events.put,
                        conversation_id=CONVERSATION_ID,
                    )
                ),
                daemon=True,
            )
            worker.start()
            approval_event = None
            while approval_event is None:
                event = events.get(timeout=10)
                if event.get("type") == "mcp_approval_required":
                    approval_event = event["approval"]

            self.assertEqual(approval_event["server"], "Google Calendar")
            persisted = graph_agent.get_graph_pending_approval(CONVERSATION_ID)
            self.assertEqual(persisted["id"], approval_event["id"])
            self.assertFalse(resolve_mcp_approval(
                CONVERSATION_ID + 1,
                approval_event["id"],
                action,
                VALID_APPROVAL,
            ))

            if action == "accept":
                self.assertFalse(resolve_mcp_approval(
                    CONVERSATION_ID,
                    approval_event["id"],
                    action,
                    {"decision": "NOT_IN_SCHEMA", "confirm": True, "count": 1},
                ))
                self.assertTrue(resolve_mcp_approval(
                    CONVERSATION_ID,
                    approval_event["id"],
                    action,
                    VALID_APPROVAL,
                ))
            else:
                self.assertTrue(resolve_mcp_approval(
                    CONVERSATION_ID,
                    approval_event["id"],
                    action,
                    {},
                ))

            worker.join(timeout=10)
            self.assertFalse(worker.is_alive(), "graph did not resume after approval")

        self.assertTrue(self.checkpoint_path.exists())
        checkpoint_state = graph_agent.get_graph_checkpoint_state(CONVERSATION_ID)
        self.assertEqual(checkpoint_state["result_text"], result_box[0])
        return result_box[0], side_effects, tool_calls

    def test_graph_executes_model_and_persists_messages(self):
        model_patch = self.patch_model([model_response(content="Done.")])
        with model_patch:
            result = graph_agent.run_graph_agent(
                "say hello",
                conversation_id=CONVERSATION_ID,
            )

        self.assertEqual(result, "Done.")
        self.assertEqual(graph_agent.add_conversation_message.call_count, 1)
        agent.safe_update_task.assert_called_with(701, "Completed", "Done.")

    def test_tool_dispatch_runs_tool_then_returns_to_model(self):
        calls = []
        model_patch = self.patch_model([
            model_response(tool_calls=[test_tool_call()]),
            model_response(content="Tool finished."),
        ])
        schema_patch = patch.object(agent, "get_relevant_tool_schemas", return_value=[TOOL_SCHEMA])
        function_patch = patch.dict(
            agent.available_functions,
            {TOOL_NAME: lambda: calls.append("called") or {"success": True}},
            clear=True,
        )
        with model_patch, schema_patch, function_patch:
            result = graph_agent.run_graph_agent("run test tool", conversation_id=CONVERSATION_ID)

        self.assertEqual(result, "Tool finished.")
        self.assertEqual(calls, ["called"])
        graph_agent.log_tool_execution.assert_called_once()

    def test_google_docs_and_sheets_tools_are_registered_and_routed(self):
        docs_schemas = get_relevant_tool_schemas([
            {"role": "user", "content": "Read the Google Doc with this ID."}
        ])
        sheets_schemas = get_relevant_tool_schemas([
            {"role": "user", "content": "Read cells from this Google Sheet."}
        ])

        docs_names = {schema["function"]["name"] for schema in docs_schemas}
        sheets_names = {schema["function"]["name"] for schema in sheets_schemas}

        self.assertIn("docs_read_doc", docs_names)
        self.assertIn("docs_update_doc", docs_names)
        self.assertIn("sheets_get_values", sheets_names)
        self.assertIn("sheets_update_values", sheets_names)

    def test_identical_failed_tool_call_is_not_executed_twice(self):
        calls = []
        failed_result = {
            "success": False,
            "error": "ExceptionGroup: PermissionError: access denied",
        }
        model_patch = self.patch_model([
            model_response(tool_calls=[test_tool_call()]),
            model_response(tool_calls=[test_tool_call()]),
            model_response(content="I could not complete that action."),
        ])
        schema_patch = patch.object(
            agent,
            "get_relevant_tool_schemas",
            return_value=[TOOL_SCHEMA],
        )

        def failing_tool():
            calls.append("called")
            return failed_result

        function_patch = patch.dict(
            agent.available_functions,
            {TOOL_NAME: failing_tool},
            clear=True,
        )
        with model_patch, schema_patch, function_patch:
            result = graph_agent.run_graph_agent(
                "run test tool",
                conversation_id=CONVERSATION_ID,
            )

        self.assertEqual(calls, ["called"])
        self.assertEqual(result.count(f"- {TOOL_NAME}:"), 1)
        self.assertIn("PermissionError: access denied", result)

    def test_drive_exception_group_format_includes_leaf_cause(self):
        error = ExceptionGroup(
            "unhandled errors in a TaskGroup",
            [PermissionError("Google Drive denied the operation")],
        )
        self.assertEqual(
            drive_tools._format_mcp_error(error),
            "ExceptionGroup: PermissionError: Google Drive denied the operation",
        )

    def test_drive_document_creation_phrases_expose_file_creation_tool(self):
        for request in (
            "Write a document in Google Drive",
            "Draft me a doc",
            "Create a Google Doc titled Weekly Plan",
            "Make a spreadsheet in Drive",
        ):
            with self.subTest(request=request):
                schemas = get_relevant_tool_schemas([
                    {"role": "user", "content": request}
                ])
                tool_names = [schema["function"]["name"] for schema in schemas]
                self.assertIn("drive_create_file", tool_names)
                expected_drive_tools = {
                    name
                    for name in agent.TOOL_REGISTRY
                    if name.startswith("drive_")
                }
                self.assertTrue(expected_drive_tools.issubset(tool_names))

    def test_approval_accept_isolated_and_persists_across_resume(self):
        result, side_effects, tool_calls = self.run_approval_case("accept")
        self.assertEqual(result, "The operation was reviewed.")
        self.assertEqual(side_effects, [VALID_APPROVAL])
        self.assertEqual(len(tool_calls), 2)

    def test_declined_approval_never_runs_sensitive_side_effect(self):
        result, side_effects, tool_calls = self.run_approval_case("decline")
        self.assertEqual(result, "The operation was reviewed.\n\nSome tool actions could not be completed:\n- sensitive_tool: The user did not approve.")
        self.assertEqual(side_effects, [])
        self.assertEqual(len(tool_calls), 2)

    def test_saved_interrupt_resumes_from_a_fresh_graph_instance(self):
        side_effects = []

        def sensitive_tool():
            response = get_mcp_approval_handler()(
                "Google Calendar",
                APPROVAL_REQUEST,
                None,
                {},
            )["calendar_approval"]
            if response["action"] == "accept":
                side_effects.append(response["content"])
                return {"success": True}
            return {"success": False, "error": "Not approved."}

        model_patch = self.patch_model([
            model_response(tool_calls=[test_tool_call()]),
            model_response(content="Resumed after restart."),
        ])
        schema_patch = patch.object(
            agent,
            "get_relevant_tool_schemas",
            return_value=[TOOL_SCHEMA],
        )
        function_patch = patch.dict(
            agent.available_functions,
            {TOOL_NAME: sensitive_tool},
            clear=True,
        )
        with model_patch, schema_patch, function_patch:
            initial_state = graph_agent._initial_state(
                "run the sensitive operation",
                CONVERSATION_ID,
            )
            connection, checkpointer = graph_agent._open_checkpointer()
            try:
                graph = graph_agent._build_graph(lambda event: None, None, checkpointer)
                paused = graph.invoke(
                    initial_state,
                    config={"configurable": {"thread_id": str(CONVERSATION_ID)}},
                )
            finally:
                connection.close()

            self.assertTrue(paused.get("__interrupt__"))
            pending = graph_agent.get_graph_pending_approval(CONVERSATION_ID)
            self.assertIsNotNone(pending)
            result = graph_agent.resume_graph_agent(
                CONVERSATION_ID,
                pending["id"],
                {"action": "accept", "content": VALID_APPROVAL},
            )

        self.assertEqual(result, "Resumed after restart.")
        self.assertEqual(side_effects, [VALID_APPROVAL])

    def test_calendar_and_drive_approval_paths_do_not_use_terminal_input(self):
        project_root = Path(__file__).resolve().parents[1]
        for filename in ("calendar_tools.py", "drive_tools.py", "mcp_approvals.py"):
            with self.subTest(filename=filename):
                source = (project_root / "automation_agent" / filename).read_text(encoding="utf-8")
                self.assertNotIn("input(", source)


if __name__ == "__main__":
    unittest.main()

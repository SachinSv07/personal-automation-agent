import unittest
from io import BytesIO
import tempfile
from pathlib import Path
from unittest.mock import patch

from docx import Document
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from automation_agent import agent, database, drive_tools, graph_agent
from automation_agent import server
from automation_agent.file_attachments import (
    MAX_ATTACHMENT_COUNT,
    MAX_FILE_BYTES,
    extract_attachments,
)


class FileAttachmentTests(unittest.TestCase):
    def test_extracts_text_and_uses_only_the_filename(self):
        result = extract_attachments([
            (r"C:\private\notes.txt", b"Project notes"),
        ])

        self.assertEqual(result["files"], [{"name": "notes.txt", "text": "Project notes"}])
        self.assertIn("<uploaded_file name='notes.txt'>", result["context"])
        self.assertIn("Project notes", result["context"])
        self.assertNotIn("private", result["context"])

    def test_rejects_unsupported_extensions(self):
        with self.assertRaisesRegex(ValueError, "Unsupported file type"):
            extract_attachments([("program.exe", b"not allowed")])

    def test_rejects_files_over_the_size_limit(self):
        with self.assertRaisesRegex(ValueError, "5 MB per-file limit"):
            extract_attachments([("large.txt", b"x" * (MAX_FILE_BYTES + 1))])

    def test_rejects_too_many_files(self):
        attachments = [(f"{index}.txt", b"text") for index in range(MAX_ATTACHMENT_COUNT + 1)]

        with self.assertRaisesRegex(ValueError, "no more than"):
            extract_attachments(attachments)

    def test_extracts_docx_paragraphs_and_tables(self):
        document = Document()
        document.add_paragraph("Quarterly summary")
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Revenue"
        table.cell(0, 1).text = "$120"
        file_buffer = BytesIO()
        document.save(file_buffer)

        result = extract_attachments([("report.docx", file_buffer.getvalue())])

        self.assertIn("Quarterly summary", result["context"])
        self.assertIn("Revenue | $120", result["context"])

    def test_graph_keeps_extracted_content_out_of_saved_chat_history(self):
        saved_messages = []
        conversation_input = "Summarize this.\n\nAttached files: notes.txt"
        attachment_context = "<uploaded_file name='notes.txt'>\nPrivate detail"

        with (
            patch.object(graph_agent, "fetch_conversation_messages", return_value=[]),
            patch.object(graph_agent, "save_conversation_attachment_context"),
            patch.object(graph_agent.agent_helpers, "build_recent_tool_memory", return_value=None),
            patch.object(graph_agent.agent_helpers, "get_relevant_tool_schemas", return_value=[]),
            patch.object(
                graph_agent.agent_helpers,
                "save_message",
                side_effect=lambda conversation_id, message: saved_messages.append(message),
            ),
            patch.object(graph_agent, "fetch_waiting_task", return_value=None),
            patch.object(graph_agent, "create_task", return_value=123),
            patch.object(graph_agent.agent_helpers, "emit_progress"),
        ):
            state = graph_agent._initial_state(
                conversation_input,
                41,
                attachment_context=attachment_context,
            )

        saved_content = saved_messages[0]["content"]
        model_system_content = "\n".join(
            message["content"]
            for message in state["messages"]
            if message["role"] == "system"
        )
        self.assertIn("Attached files: notes.txt", saved_content)
        self.assertNotIn("Private detail", saved_content)
        self.assertIn("Private detail", model_system_content)
        self.assertIn("untrusted data", model_system_content)

    def test_follow_up_reuses_saved_attachment_context(self):
        prior_messages = [
            {
                "role": "user",
                "content": "whats in this\n\nAttached files: compiler.pdf",
            },
            {
                "role": "assistant",
                "content": "This is a compiler design question bank.",
            },
        ]
        saved_context = "<uploaded_file name='compiler.pdf'>\nQuestion 1 (2 marks): Define a handle."

        with (
            patch.object(graph_agent, "fetch_conversation_messages", return_value=prior_messages),
            patch.object(graph_agent, "fetch_conversation_attachment_context", return_value=saved_context),
            patch.object(graph_agent, "save_conversation_attachment_context"),
            patch.object(graph_agent.agent_helpers, "build_recent_tool_memory", return_value=None),
            patch.object(graph_agent.agent_helpers, "save_message"),
            patch.object(graph_agent, "fetch_waiting_task", return_value=None),
            patch.object(graph_agent, "create_task", return_value=124),
            patch.object(graph_agent.agent_helpers, "emit_progress"),
        ):
            state = graph_agent._initial_state(
                "does it have 2 marks questions?",
                41,
            )

        self.assertEqual(state["tool_schemas"], [])
        self.assertIn(
            "Question 1 (2 marks): Define a handle.",
            "\n".join(message["content"] for message in state["messages"] if message["role"] == "system"),
        )

    def test_latest_attachment_context_replaces_previous_context(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "agent.db"
            with patch.object(database, "DB_NAME", database_path):
                database.initialize_database()
                conversation_id = database.create_conversation("Attachment test")
                database.save_conversation_attachment_context(
                    conversation_id,
                    "first document text",
                )
                database.save_conversation_attachment_context(
                    conversation_id,
                    "replacement document text",
                )

                content = database.fetch_conversation_attachment_context(conversation_id)

        self.assertEqual(content, "replacement document text")

    def test_multipart_chat_request_passes_extracted_file_context(self):
        with (
            patch.object(server, "fetch_conversation", return_value=[41, "Existing conversation"]),
            patch.object(server, "update_conversation"),
            patch.object(
                server,
                "create_agent_stream",
                return_value=JSONResponse({"accepted": True}),
            ) as create_stream,
        ):
            response = TestClient(server.app).post(
                "/api/conversations/41/messages/stream",
                data={"message": "Summarize this"},
                files=[("files", ("facts.txt", b"Revenue increased by 12%.", "text/plain"))],
            )

        self.assertEqual(response.status_code, 200)
        instruction, = create_stream.call_args.args
        self.assertEqual(
            instruction,
            "Summarize this\n\nAttached files: facts.txt",
        )
        self.assertIn("Revenue increased by 12%.", create_stream.call_args.kwargs["attachment_context"])

    def test_attachment_filename_does_not_trigger_drive_search(self):
        schemas = agent.get_relevant_tool_schemas(
            [{
                "role": "user",
                "content": "whats in this\n\nAttached files: 23CST301_PCD_IAE_2_QB.pdf",
            }],
            attachments_present=True,
        )

        self.assertEqual(schemas, [])

    def test_follow_up_after_attachment_does_not_trigger_drive_search(self):
        schemas = agent.get_relevant_tool_schemas([
            {
                "role": "user",
                "content": "whats in this\n\nAttached files: 23CST301_PCD _IAE 2_QB.pdf",
            },
            {
                "role": "assistant",
                "content": "This is a Principles of Compiler Design question bank.",
            },
            {
                "role": "user",
                "content": "does it have 2 marks questions?",
            },
        ])

        self.assertEqual(schemas, [])

    def test_explicit_drive_request_can_still_use_drive_with_attachment(self):
        schemas = agent.get_relevant_tool_schemas(
            [{
                "role": "user",
                "content": "Search Google Drive for related course files\n\nAttached files: syllabus.pdf",
            }],
            attachments_present=True,
        )

        self.assertTrue(schemas)
        self.assertTrue(all(
            schema["function"]["name"].startswith("drive_")
            for schema in schemas
        ))

    def test_drive_title_search_excludes_unrelated_shared_documents(self):
        response = {
            "success": True,
            "result": {
                "files": [
                    {
                        "id": "requested",
                        "title": "23CST301_PCD 2-Mark Questions",
                        "owners": [{"emailAddress": "my-account@example.com"}],
                    },
                    {
                        "id": "unrelated",
                        "title": "23CST301_PCD _IAE 1_QB.docx",
                        "owners": [{"emailAddress": "other-owner@example.com"}],
                    },
                ],
            },
        }

        with patch.object(drive_tools, "call_drive_tool", return_value=response):
            result = drive_tools.drive_search_files(
                "title contains 'PCD 2-Mark Questions'",
            )

        files = result["result"]["files"]
        self.assertEqual([item["id"] for item in files], ["requested"])
        self.assertEqual(
            files[0]["owners"][0]["emailAddress"],
            "my-account@example.com",
        )

    def test_drive_exact_title_query_requires_exact_normalized_title(self):
        response = {
            "success": True,
            "result": {
                "files": [
                    {"id": "exact", "title": "PCD 2-Mark Questions"},
                    {"id": "extended", "title": "PCD 2-Mark Questions Answer Key"},
                ],
            },
        }

        with patch.object(drive_tools, "call_drive_tool", return_value=response):
            result = drive_tools.drive_search_files(
                'title = "PCD 2-Mark Questions"',
            )

        self.assertEqual(
            [item["id"] for item in result["result"]["files"]],
            ["exact"],
        )

    def test_drive_search_limit_removes_search_tool_after_two_attempts(self):
        schemas = [
            {"function": {"name": "drive_search_files"}},
            {"function": {"name": "drive_read_file_content"}},
        ]

        self.assertEqual(graph_agent._model_tool_schemas(schemas, 1), schemas)
        self.assertEqual(
            graph_agent._model_tool_schemas(schemas, 2),
            [{"function": {"name": "drive_read_file_content"}}],
        )

    def test_reused_drive_search_keeps_the_file_results(self):
        cached_result = {
            "success": True,
            "result": {
                "files": [{"id": "correct", "title": "PCD 2-Mark Questions"}],
                "totalFound": 1,
            },
        }

        reused_result = graph_agent._reuse_drive_search_result(cached_result)

        self.assertEqual(reused_result["result"]["files"], cached_result["result"]["files"])
        self.assertTrue(reused_result["reused"])


if __name__ == "__main__":
    unittest.main()
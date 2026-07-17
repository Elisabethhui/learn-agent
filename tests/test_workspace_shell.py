from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from learning_agent.workspace_shell import WorkspaceShellSnapshot, build_workspace_shell_app, render_workspace_shell_html


def invoke_wsgi_app(app, path: str = "/", query_string: str = "") -> tuple[str, list[tuple[str, str]], str]:
    environ = {
        "REQUEST_METHOD": "GET",
        "SCRIPT_NAME": "",
        "PATH_INFO": path,
        "QUERY_STRING": query_string,
        "SERVER_NAME": "127.0.0.1",
        "SERVER_PORT": "8000",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(b""),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
    }
    captured: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = headers

    body = b"".join(app(environ, start_response)).decode("utf-8")
    return captured["status"], captured["headers"], body


def invoke_wsgi_json(
    app,
    *,
    method: str,
    path: str,
    payload: dict | None = None,
    query_string: str = "",
) -> tuple[str, dict[str, str], dict]:
    import json

    body = json.dumps(payload or {}).encode("utf-8")
    environ = {
        "REQUEST_METHOD": method,
        "SCRIPT_NAME": "",
        "PATH_INFO": path,
        "QUERY_STRING": query_string,
        "SERVER_NAME": "127.0.0.1",
        "SERVER_PORT": "8000",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "CONTENT_LENGTH": str(len(body)),
        "CONTENT_TYPE": "application/json",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(body),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
    }
    captured: dict[str, object] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = dict(headers)

    response_body = b"".join(app(environ, start_response)).decode("utf-8")
    return captured["status"], captured["headers"], json.loads(response_body)


class WorkspaceShellTest(unittest.TestCase):
    def test_default_shell_renders_the_home_view_and_sidebar_navigation(self) -> None:
        html = render_workspace_shell_html()

        self.assertIn("学习工作台", html)
        self.assertIn("对话主视觉", html)
        self.assertIn("当前目标：", html)
        self.assertIn("当前阶段：", html)
        self.assertIn("Compact baseline", html)
        self.assertIn("Next checkpoint", html)
        self.assertIn("Learning memory summary", html)
        self.assertIn("输入问题，继续对话", html)
        self.assertIn("data-section=\"composer\"", html)
        self.assertIn("data-conversation-id-value", html)
        self.assertIn("const messageText", html)
        self.assertIn("client_message_id", html)
        self.assertNotIn("action_type", html)
        self.assertIn("data-view=\"home\"", html)
        self.assertIn("data-view=\"materials\"", html)
        self.assertIn("data-view=\"path\"", html)
        self.assertIn("data-view=\"history\"", html)
        self.assertIn("data-view=\"settings\"", html)
        self.assertIn("导入", html)
        self.assertIn("导出", html)
        self.assertIn("只读壳层", html)
        self.assertIn("当前页面", html)
        self.assertIn("Provider status has not been checked yet.", html)
        self.assertIn("position: fixed", html)
        self.assertNotIn("provenance graph", html.lower())
        self.assertNotIn("audit report", html.lower())
        self.assertNotIn("runtime event log", html.lower())
        self.assertNotIn("login", html.lower())
        self.assertNotIn("multi-user", html.lower())

    def test_view_query_changes_the_main_content_area(self) -> None:
        html = render_workspace_shell_html(view="materials")

        self.assertIn("资料库", html)
        self.assertIn("data-view=\"materials\"", html)
        self.assertIn("资料库是独立视图", html)
        self.assertIn("学习工作台", html)

    def test_learning_path_view_renders_the_five_stage_curriculum_and_runtime_state(self) -> None:
        html = render_workspace_shell_html(view="path")
        html_en = render_workspace_shell_html(view="path", lang="en")

        self.assertIn("学习路径", html)
        self.assertIn("data-view=\"path\"", html)
        self.assertIn("五阶段路径", html)
        self.assertIn("Foundation", html)
        self.assertIn("Core", html)
        self.assertIn("Application", html)
        self.assertIn("Reinforcement", html)
        self.assertIn("Review", html)
        self.assertIn("当前阶段", html)
        self.assertIn("class=\"path-node is-current\"", html)
        self.assertIn("data-action=\"continue-conversation\"", html)
        self.assertIn("stage=Core", html)
        self.assertIn("课程生命周期状态", html)
        self.assertIn("版本历史", html)
        self.assertIn("检查点状态", html)
        self.assertIn("复习状态", html)
        self.assertIn("remediation before rollback", html.lower())
        self.assertIn("remediation required before rollback", html.lower())
        self.assertIn("只读学习路径", html)
        self.assertIn("路径页只读", html)
        self.assertNotIn("source extraction", html.lower())
        self.assertNotIn("target clarification", html.lower())
        self.assertNotIn("curriculum orchestration", html.lower())

        self.assertIn("Learning Path", html_en)
        self.assertIn("Five-stage path", html_en)
        self.assertIn("Current stage", html_en)
        self.assertIn("Curriculum lifecycle state", html_en)
        self.assertIn("Version history", html_en)
        self.assertIn("Checkpoint state", html_en)
        self.assertIn("Review state", html_en)
        self.assertIn("Remediation before rollback", html_en)
        self.assertIn("Continue conversation", html_en)
        self.assertIn("stage=Core", html_en)
        self.assertIn("Read-only learning path", html_en)

    def test_history_view_renders_revision_curriculum_runtime_and_release_gate_summaries(self) -> None:
        html = render_workspace_shell_html(view="history")
        html_en = render_workspace_shell_html(view="history", lang="en")

        self.assertIn("历史", html)
        self.assertIn("data-view=\"history\"", html)
        self.assertIn("目标修订记录", html)
        self.assertIn("课程版本历史", html)
        self.assertIn("Runtime 事件摘要", html)
        self.assertIn("评估 / 发布门禁摘要", html)
        self.assertIn("target-revision-001", html)
        self.assertIn("curriculum-001-v3", html)
        self.assertIn("release-ready", html)
        self.assertIn("<details class=\"audit-details\">", html)
        self.assertNotIn("full trace replay", html.lower())
        self.assertNotIn("login", html.lower())
        self.assertNotIn("multi-user", html.lower())

        self.assertIn("History", html_en)
        self.assertIn("Target revision records", html_en)
        self.assertIn("Curriculum version history", html_en)
        self.assertIn("Runtime event summary", html_en)
        self.assertIn("Evaluation / release gate summary", html_en)
        self.assertIn("Detailed audit", html_en)
        self.assertIn("Full trace replay", html_en)
        self.assertIn("Release gate", html_en)

    def test_settings_view_renders_language_switch_and_policy_summaries(self) -> None:
        html = render_workspace_shell_html(view="settings")
        html_en = render_workspace_shell_html(view="settings", lang="en")

        self.assertIn("设置", html)
        self.assertIn("data-view=\"settings\"", html)
        self.assertIn("中文", html)
        self.assertIn("EN", html)
        self.assertIn("导入 / 导出管理", html)
        self.assertIn("学习记忆管理", html)
        self.assertIn("数据生命周期 / 保留", html)
        self.assertIn("Runtime 策略 / token budget", html)
        self.assertIn("Validation-gated long-term memory", html)
        self.assertIn("short-term TTL 24h", html)
        self.assertIn("source material", html.lower())
        self.assertIn("version history", html.lower())
        self.assertNotIn("login", html.lower())
        self.assertNotIn("multi-user", html.lower())

        self.assertIn("Settings", html_en)
        self.assertIn("Language, memory, retention, and policy", html_en)
        self.assertIn("Import / export management", html_en)
        self.assertIn("Learning-memory management", html_en)
        self.assertIn("Data lifecycle / retention", html_en)
        self.assertIn("Runtime policy / token budget", html_en)
        self.assertIn("Token budgets", html_en)
        self.assertIn("Checkpoint thresholds", html_en)
        self.assertIn("Review cadence", html_en)

    def test_materials_view_renders_source_materials_and_provenance_summary(self) -> None:
        html = render_workspace_shell_html(view="materials")
        html_en = render_workspace_shell_html(view="materials", lang="en")

        self.assertIn("来源材料列表", html)
        self.assertIn("Raw -&gt; Draft -&gt; Canonical", html)
        self.assertIn("贡献记录", html)
        self.assertIn("紧凑 provenance 摘要", html)
        self.assertIn("src-001", html)
        self.assertIn("src-002", html)
        self.assertIn("file:///documents/notes.pdf", html)
        self.assertIn("https://example.com/lesson", html)
        self.assertIn("retain", html)
        self.assertIn("transform", html)
        self.assertIn("recompute", html)
        self.assertIn("Confidence 0.92", html)
        self.assertIn("Detach detached", html)
        self.assertIn("Recompute recompute pending", html)
        self.assertIn("PDF", html)
        self.assertIn("image", html)
        self.assertIn("scan", html)
        self.assertIn("URL", html)
        self.assertNotIn("file manager", html.lower())
        self.assertNotIn("delete file", html.lower())
        self.assertNotIn("new folder", html.lower())

        self.assertIn("Source material library", html_en)
        self.assertIn("Source material list", html_en)
        self.assertIn("Contribution records", html_en)
        self.assertIn("Compact provenance summary", html_en)
        self.assertIn("Read-only runtime snapshot", html_en)
        self.assertIn("PDF", html_en)
        self.assertIn("image", html_en)
        self.assertIn("scan", html_en)
        self.assertIn("URL", html_en)

    def test_english_language_mode_flips_primary_labels(self) -> None:
        html = render_workspace_shell_html(lang="en")

        self.assertIn("Learning Workspace", html)
        self.assertIn("Materials Library", html)
        self.assertIn("Learning Path", html)
        self.assertIn("History", html)
        self.assertIn("Settings", html)
        self.assertIn("Conversation first", html)
        self.assertIn("Current target:", html)
        self.assertIn("Current stage:", html)
        self.assertIn("Read-only shell", html)
        self.assertIn("data-lang=\"en\"", html)
        self.assertIn("Import", html)
        self.assertIn("Export", html)

    def test_wsgi_app_defaults_to_home_and_rejects_non_root_paths(self) -> None:
        app = build_workspace_shell_app()

        status, _, html = invoke_wsgi_app(app)
        self.assertEqual(status, "200 OK")
        self.assertIn("data-view=\"home\"", html)

        status, _, body = invoke_wsgi_app(app, path="/missing")
        self.assertEqual(status, "404 Not Found")
        self.assertEqual(body, "Not Found")

    def test_wsgi_app_reads_a_shell_snapshot_without_business_mutation(self) -> None:
        calls: list[str] = []

        def load_snapshot() -> WorkspaceShellSnapshot:
            calls.append("load")
            return WorkspaceShellSnapshot(default_view="settings", default_lang="en")

        app = build_workspace_shell_app(load_snapshot)

        status, _, html = invoke_wsgi_app(app)

        self.assertEqual(status, "200 OK")
        self.assertEqual(calls, ["load"])
        self.assertIn('data-view="settings"', html)
        self.assertIn('data-lang="en"', html)
        self.assertIn("Read-only shell", html)

    def test_workspace_shell_post_message_endpoint_supports_composer_submit(self) -> None:
        app = build_workspace_shell_app()

        status, _headers, payload = invoke_wsgi_json(
            app,
            method="POST",
            path="/message",
            payload={
                "conversation_id": None,
                "client_message_id": "ui-test-submit",
                "text": "I want to learn RAG evaluation",
                "lang": "en",
                "view": "home",
            },
        )

        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["conversation_id"], "local-conversation")
        self.assertEqual(payload["user_message"]["text"], "I want to learn RAG evaluation")
        self.assertEqual(payload["user_message"]["client_message_id"], "ui-test-submit")
        self.assertEqual(payload["assistant_message"]["role"], "assistant")
        self.assertEqual(payload["provider_status"]["mode"], "no-key")
        self.assertIn("No API key", payload["provider_status"]["summary"])
        self.assertEqual(
            [turn["role"] for turn in payload["workspace_projection"]["snapshot"]["home"]["conversation"]],
            ["user", "assistant"],
        )

    def test_workspace_shell_rejects_empty_composer_submit_without_turn(self) -> None:
        app = build_workspace_shell_app()

        status, _headers, payload = invoke_wsgi_json(
            app,
            method="POST",
            path="/message",
            payload={
                "conversation_id": "conv-empty-ui",
                "client_message_id": "ui-empty-submit",
                "text": "  \n ",
                "lang": "en",
                "view": "home",
            },
        )
        read_status, _read_headers, read_payload = invoke_wsgi_json(
            app,
            method="GET",
            path="/workspace",
            query_string="conversation_id=conv-empty-ui&lang=en&view=home",
        )

        self.assertEqual(status, "400 Bad Request")
        self.assertEqual(payload["error"], "validation_error")
        self.assertIn("text", payload["message"])
        self.assertEqual(read_status, "200 OK")
        self.assertEqual(read_payload["messages"], [])

    def test_workspace_shell_workspace_read_shows_no_key_reply_and_summary_after_submit(self) -> None:
        app = build_workspace_shell_app()
        invoke_wsgi_json(
            app,
            method="POST",
            path="/message",
            payload={
                "conversation_id": "conv-no-key-ui",
                "client_message_id": "ui-no-key-submit",
                "text": "Please help me review vector search",
                "lang": "en",
                "view": "home",
            },
        )

        status, _headers, payload = invoke_wsgi_json(
            app,
            method="GET",
            path="/workspace",
            query_string="conversation_id=conv-no-key-ui&lang=en&view=home",
        )

        self.assertEqual(status, "200 OK")
        self.assertEqual([message["role"] for message in payload["messages"]], ["user", "assistant"])
        self.assertIn("review", payload["messages"][1]["text"].lower())
        self.assertEqual(payload["provider_status"]["mode"], "no-key")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["runtime_status"]["provider_mode"], "no-key")
        self.assertIn("no-key", payload["workspace_projection"]["signal"])

    def test_workspace_shell_page_preserves_query_conversation_id_for_composer(self) -> None:
        app = build_workspace_shell_app()

        status, _headers, body = invoke_wsgi_app(
            app,
            path="/",
            query_string="conversation_id=ui-clarifying&lang=en&view=home",
        )

        self.assertEqual(status, "200 OK")
        self.assertIn('data-conversation-id="ui-clarifying"', body)


if __name__ == "__main__":
    unittest.main()

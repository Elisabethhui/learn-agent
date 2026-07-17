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
        self.assertIn("data-view=\"home\"", html)
        self.assertIn("data-view=\"materials\"", html)
        self.assertIn("data-view=\"path\"", html)
        self.assertIn("data-view=\"history\"", html)
        self.assertIn("data-view=\"settings\"", html)
        self.assertIn("导入", html)
        self.assertIn("导出", html)
        self.assertIn("只读壳层", html)
        self.assertIn("当前页面", html)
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
        self.assertIn("页面壳层", html)
        self.assertIn("学习工作台", html)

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


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import json
import sys
import unittest
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from learning_agent.message_api import MessageApi, create_default_message_api, create_vault_backed_message_api
from learning_agent.model_provider import ModelRequest, ModelResponse, ProviderStatus
from learning_agent.prompt_runner import PromptRunner
from learning_agent.runtime_controller import AgentRuntimeController, InMemoryRuntimeTurnStore


class MessageApiTest(unittest.TestCase):
    def test_get_workspace_creates_or_selects_active_conversation_with_projection(self) -> None:
        api = create_default_message_api()

        status, headers, payload = _get_json(api, "/workspace", "conversation_id=conv-read&lang=en&view=home")

        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["Content-Type"], "application/json")
        self.assertEqual(payload["conversation_id"], "conv-read")
        self.assertEqual(payload["messages"], [])
        self.assertEqual(payload["provider_status"]["mode"], "no-key")
        self.assertEqual(payload["runtime_status"], "active")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["default_view"], "home")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["default_lang"], "en")
        runtime_status = payload["workspace_projection"]["snapshot"]["runtime_status"]
        self.assertEqual(runtime_status["conversation_id"], "conv-read")
        self.assertEqual(runtime_status["provider_mode"], "no-key")
        self.assertEqual(runtime_status["provider_status"], "completed")
        self.assertFalse(runtime_status["degraded"])

    def test_get_workspace_without_conversation_id_returns_server_active_conversation(self) -> None:
        api = create_default_message_api()

        status, _headers, payload = _get_json(api, "/workspace")

        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["conversation_id"], "local-conversation")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["runtime_status"]["conversation_id"], "local-conversation")

    def test_get_workspace_without_conversation_id_returns_latest_active_conversation(self) -> None:
        api = create_default_message_api()
        _post_json(
            api,
            "/message",
            _message_body(conversation_id="conv-active", client_message_id="client-active"),
        )

        status, _headers, payload = _get_json(api, "/workspace")

        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["conversation_id"], "conv-active")
        self.assertEqual([message["role"] for message in payload["messages"]], ["user", "assistant"])

    def test_post_message_success_returns_turn_contract(self) -> None:
        api = create_default_message_api()

        status, headers, payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-http",
                client_message_id="client-http",
                text="I want to learn vector databases",
            ),
        )

        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["Content-Type"], "application/json")
        self.assertEqual(payload["conversation_id"], "conv-http")
        self.assertEqual(payload["run_status"], "completed")
        self.assertEqual(payload["provider_status"]["mode"], "no-key")
        self.assertEqual(payload["detected_intent"]["intent"], "target_clarification")
        self.assertEqual(payload["user_message"]["role"], "user")
        self.assertEqual(payload["user_message"]["client_message_id"], "client-http")
        self.assertEqual(payload["assistant_message"]["role"], "assistant")
        self.assertEqual(len(payload["event_ids"]), 7)
        self.assertTrue(payload["workspace_projection"]["projection_updated"])
        self.assertEqual(payload["workspace_projection"]["snapshot"]["default_view"], "home")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["default_lang"], "en")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["runtime_status"]["provider_mode"], "no-key")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["runtime_status"]["runtime_status"], "active")
        self.assertFalse(payload["duplicate"])

    def test_get_workspace_after_post_message_reads_messages_and_snapshot(self) -> None:
        api = create_default_message_api()

        post_status, _post_headers, post_payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-read-after-write",
                client_message_id="client-read-after-write",
                text="I want to learn retrieval augmented generation",
            ),
        )
        get_status, _get_headers, get_payload = _get_json(
            api,
            "/workspace",
            "conversation_id=conv-read-after-write&lang=en&view=home",
        )

        self.assertEqual(post_status, "200 OK")
        self.assertEqual(get_status, "200 OK")
        self.assertEqual(get_payload["conversation_id"], "conv-read-after-write")
        self.assertEqual(
            [message["role"] for message in get_payload["messages"]],
            ["user", "assistant"],
        )
        self.assertEqual(
            get_payload["messages"][0]["message_id"],
            post_payload["user_message"]["message_id"],
        )
        self.assertEqual(
            get_payload["messages"][1]["message_id"],
            post_payload["assistant_message"]["message_id"],
        )
        projection = get_payload["workspace_projection"]["snapshot"]
        self.assertEqual(
            [turn["role"] for turn in projection["home"]["conversation"]],
            ["user", "assistant"],
        )
        self.assertEqual(projection["runtime_status"]["provider_mode"], "no-key")
        self.assertEqual(projection["runtime_status"]["provider_status"], "completed")
        self.assertEqual(projection["runtime_status"]["runtime_status"], "active")

    def test_get_workspace_returns_recent_messages_only(self) -> None:
        api = create_default_message_api()
        for index in range(11):
            _post_json(
                api,
                "/message",
                _message_body(
                    conversation_id="conv-recent",
                    client_message_id=f"client-recent-{index}",
                    text=f"general hello {index}",
                ),
            )

        status, _headers, payload = _get_json(api, "/workspace", "conversation_id=conv-recent")

        self.assertEqual(status, "200 OK")
        self.assertEqual(len(payload["messages"]), 20)
        self.assertEqual(payload["messages"][0]["client_message_id"], "client-recent-1")
        self.assertEqual(payload["messages"][-1]["role"], "assistant")

    def test_post_message_rejects_empty_text_before_turn(self) -> None:
        store = InMemoryRuntimeTurnStore()
        api = create_default_message_api(store=store)

        status, _headers, payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-empty",
                client_message_id="client-empty",
                text=" \n\t ",
            ),
        )

        self.assertEqual(status, "400 Bad Request")
        self.assertEqual(payload["error"], "validation_error")
        self.assertIn("text", payload["message"])
        self.assertEqual(store.messages_for("conv-empty"), ())
        self.assertEqual(store.events_for("conv-empty"), ())

    def test_post_message_rejects_ui_owned_action_type(self) -> None:
        store = InMemoryRuntimeTurnStore()
        api = create_default_message_api(store=store)

        status, _headers, payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-action",
                client_message_id="client-action",
                text="Please help me learn agents",
                action_type="clarify_target",
            ),
        )

        self.assertEqual(status, "400 Bad Request")
        self.assertEqual(payload["error"], "validation_error")
        self.assertIn("action_type", payload["message"])
        self.assertEqual(store.messages_for("conv-action"), ())
        self.assertEqual(store.events_for("conv-action"), ())

    def test_duplicate_client_message_returns_prior_turn_without_duplicate_side_effects(self) -> None:
        store = InMemoryRuntimeTurnStore()
        api = create_default_message_api(store=store)
        body = _message_body(
            conversation_id="conv-dup-http",
            client_message_id="client-dup-http",
            text="I want to learn agent systems",
        )

        first_status, _first_headers, first_payload = _post_json(api, "/message", body)
        second_status, _second_headers, second_payload = _post_json(api, "/message", body)

        self.assertEqual(first_status, "200 OK")
        self.assertEqual(second_status, "200 OK")
        self.assertFalse(first_payload["duplicate"])
        self.assertTrue(second_payload["duplicate"])
        self.assertEqual(first_payload["user_message"]["message_id"], second_payload["user_message"]["message_id"])
        self.assertEqual(
            first_payload["assistant_message"]["message_id"],
            second_payload["assistant_message"]["message_id"],
        )
        self.assertEqual(first_payload["event_ids"], second_payload["event_ids"])
        self.assertEqual(len(store.messages_for("conv-dup-http")), 2)
        self.assertEqual(len(store.events_for("conv-dup-http")), 7)

    def test_post_message_interface_demonstrates_target_clarification_paths(self) -> None:
        store = InMemoryRuntimeTurnStore()
        api = create_default_message_api(store=store)

        clarify_status, _headers, clarify_payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-interface-clarify",
                client_message_id="client-interface-clarify-1",
                text="I want to learn AI",
            ),
        )
        _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-interface-converge",
                client_message_id="client-interface-converge-1",
                text="I want to learn AI",
            ),
        )
        converge_status, _headers, converge_payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-interface-converge",
                client_message_id="client-interface-converge-2",
                text="I want to build a RAG assistant for my notes",
            ),
        )
        _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-interface-fallback",
                client_message_id="client-interface-fallback-0",
                text="I want to learn AI",
            ),
        )
        for index in range(1, 6):
            fallback_status, _headers, fallback_payload = _post_json(
                api,
                "/message",
                _message_body(
                    conversation_id="conv-interface-fallback",
                    client_message_id=f"client-interface-fallback-{index}",
                    text="still broad",
                ),
            )

        self.assertEqual(clarify_status, "200 OK")
        self.assertEqual(clarify_payload["assistant_message"]["metadata"]["clarification_status"], "clarifying")
        self.assertEqual(converge_status, "200 OK")
        self.assertEqual(converge_payload["assistant_message"]["metadata"]["clarification_status"], "stable")
        self.assertEqual(store.runtime_state_for("conv-interface-converge").phase, "baseline")
        self.assertEqual(fallback_status, "200 OK")
        self.assertEqual(fallback_payload["assistant_message"]["metadata"]["clarification_status"], "candidate_fallback")
        self.assertEqual(len(fallback_payload["assistant_message"]["metadata"]["candidate_targets"]), 3)
        self.assertIsNotNone(fallback_payload["assistant_message"]["metadata"]["recommended_target"])
        assistant_text = fallback_payload["assistant_message"]["text"]
        self.assertIn("Build practical skills in I want to learn AI", assistant_text)
        self.assertIn("Recommended: Build practical skills in I want to learn AI", assistant_text)

    def test_vault_backed_message_api_reload_preserves_workspace_conversation(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            api = create_vault_backed_message_api(tmpdir)
            post_status, _post_headers, post_payload = _post_json(
                api,
                "/message",
                _message_body(
                    conversation_id="conv-vault-api",
                    client_message_id="client-vault-api",
                    text="I want to learn vector databases",
                ),
            )
            reloaded_api = create_vault_backed_message_api(tmpdir)

            get_status, _get_headers, get_payload = _get_json(
                reloaded_api,
                "/workspace",
                "conversation_id=conv-vault-api&lang=en&view=home",
            )

            self.assertEqual(post_status, "200 OK")
            self.assertEqual(get_status, "200 OK")
            self.assertEqual([message["role"] for message in get_payload["messages"]], ["user", "assistant"])
            self.assertEqual(get_payload["messages"][0]["message_id"], post_payload["user_message"]["message_id"])
            self.assertEqual(get_payload["messages"][1]["message_id"], post_payload["assistant_message"]["message_id"])
            self.assertEqual(get_payload["workspace_projection"]["snapshot"]["runtime_status"]["conversation_id"], "conv-vault-api")
            self.assertEqual(get_payload["workspace_projection"]["snapshot"]["home"]["conversation"][0]["role"], "user")

    def test_duplicate_client_message_without_conversation_id_uses_server_conversation(self) -> None:
        api = create_default_message_api()
        body = _message_body(conversation_id=None, client_message_id="client-no-conv")

        first_status, _first_headers, first_payload = _post_json(api, "/message", body)
        second_status, _second_headers, second_payload = _post_json(api, "/message", body)

        self.assertEqual(first_status, "200 OK")
        self.assertEqual(second_status, "200 OK")
        self.assertEqual(first_payload["conversation_id"], "local-conversation")
        self.assertFalse(first_payload["duplicate"])
        self.assertTrue(second_payload["duplicate"])
        self.assertEqual(first_payload["user_message"]["message_id"], second_payload["user_message"]["message_id"])

    def test_duplicate_client_message_detects_existing_store_turn_for_new_api_instance(self) -> None:
        store = InMemoryRuntimeTurnStore()
        first_api = create_default_message_api(store=store)
        second_api = create_default_message_api(store=store)
        body = _message_body(conversation_id="conv-reused-store", client_message_id="client-reused-store")

        first_status, _first_headers, first_payload = _post_json(first_api, "/message", body)
        second_status, _second_headers, second_payload = _post_json(second_api, "/message", body)

        self.assertEqual(first_status, "200 OK")
        self.assertEqual(second_status, "200 OK")
        self.assertFalse(first_payload["duplicate"])
        self.assertTrue(second_payload["duplicate"])
        self.assertEqual(first_payload["assistant_message"]["message_id"], second_payload["assistant_message"]["message_id"])

    def test_post_message_rejects_blank_client_message_id(self) -> None:
        api = create_default_message_api()

        status, _headers, payload = _post_json(api, "/message", _message_body(client_message_id="  "))

        self.assertEqual(status, "400 Bad Request")
        self.assertEqual(payload["error"], "validation_error")
        self.assertIn("client_message_id", payload["message"])

    def test_degraded_provider_response_returns_degraded_run_status(self) -> None:
        store = InMemoryRuntimeTurnStore()
        api = MessageApi(
            AgentRuntimeController(
                store=store,
                prompt_runner=PromptRunner(_DegradedProvider()),
            ),
            store,
        )

        status, _headers, payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-degraded",
                client_message_id="client-degraded",
                text="hello there",
            ),
        )

        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["run_status"], "degraded")
        self.assertTrue(payload["provider_status"]["degraded"])
        self.assertEqual(payload["provider_status"]["status"], "degraded")
        self.assertIn("fallback", payload["assistant_message"]["text"])

    def test_provider_failure_returns_degraded_fallback_contract(self) -> None:
        store = InMemoryRuntimeTurnStore()
        api = MessageApi(
            AgentRuntimeController(
                store=store,
                prompt_runner=PromptRunner(_FailingProvider()),
            ),
            store,
        )

        status, _headers, payload = _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-http-provider-failure",
                client_message_id="client-http-provider-failure",
                text="I want to learn agent debugging",
            ),
        )

        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["run_status"], "degraded")
        self.assertEqual(payload["provider_status"]["status"], "failed")
        self.assertTrue(payload["provider_status"]["degraded"])
        self.assertEqual(payload["user_message"]["text"], "I want to learn agent debugging")
        self.assertIn("message was saved", payload["assistant_message"]["text"])
        self.assertIn("model.call.failed", [event.event_type for event in store.events_for("conv-http-provider-failure")])
        self.assertIn(
            "agent.reply.fallback_generated",
            [event.event_type for event in store.events_for("conv-http-provider-failure")],
        )

    def test_get_workspace_after_degraded_post_preserves_visible_degraded_status(self) -> None:
        store = InMemoryRuntimeTurnStore()
        api = MessageApi(
            AgentRuntimeController(
                store=store,
                prompt_runner=PromptRunner(_DegradedProvider()),
            ),
            store,
        )

        _post_json(
            api,
            "/message",
            _message_body(
                conversation_id="conv-degraded-read",
                client_message_id="client-degraded-read",
                text="hello there",
            ),
        )
        status, _headers, payload = _get_json(api, "/workspace", "conversation_id=conv-degraded-read")

        self.assertEqual(status, "200 OK")
        self.assertEqual(payload["provider_status"]["mode"], "test-degraded")
        self.assertEqual(payload["provider_status"]["status"], "degraded")
        self.assertTrue(payload["provider_status"]["degraded"])
        runtime_status = payload["workspace_projection"]["snapshot"]["runtime_status"]
        self.assertEqual(runtime_status["provider_mode"], "test-degraded")
        self.assertEqual(runtime_status["provider_status"], "degraded")
        self.assertTrue(runtime_status["degraded"])


class _DegradedProvider:
    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text="Provider fallback reply.",
            provider_status=ProviderStatus(
                mode="test-degraded",
                status="degraded",
                summary="Synthetic degraded provider response.",
                degraded=True,
            ),
            structured_payload={
                "intent": "general_support",
                "confidence": 0.31,
                "reply_text": "Provider fallback reply.",
                "provider_status": {"mode": "test-degraded", "status": "degraded"},
            },
        )


class _FailingProvider:
    def generate(self, request: ModelRequest) -> ModelResponse:
        raise RuntimeError("synthetic provider outage")


def _message_body(**overrides: Any) -> dict[str, Any]:
    body = {
        "conversation_id": "conv-http",
        "client_message_id": "client-http",
        "text": "I want to learn vector databases",
        "lang": "en",
        "view": "home",
    }
    body.update(overrides)
    return body


def _post_json(api: MessageApi, path: str, body: dict[str, Any]) -> tuple[str, dict[str, str], dict[str, Any]]:
    encoded = json.dumps(body).encode("utf-8")
    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": path,
        "CONTENT_LENGTH": str(len(encoded)),
        "wsgi.input": BytesIO(encoded),
    }
    captured: dict[str, Any] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = dict(headers)

    response_body = b"".join(api.wsgi_app(environ, start_response))
    return captured["status"], captured["headers"], json.loads(response_body.decode("utf-8"))


def _get_json(api: MessageApi, path: str, query_string: str = "") -> tuple[str, dict[str, str], dict[str, Any]]:
    environ = {
        "REQUEST_METHOD": "GET",
        "PATH_INFO": path,
        "QUERY_STRING": query_string,
        "CONTENT_LENGTH": "0",
        "wsgi.input": BytesIO(b""),
    }
    captured: dict[str, Any] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = dict(headers)

    response_body = b"".join(api.wsgi_app(environ, start_response))
    return captured["status"], captured["headers"], json.loads(response_body.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()

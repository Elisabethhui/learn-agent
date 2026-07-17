from __future__ import annotations

import json
import sys
import unittest
from io import BytesIO
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from learning_agent.message_api import MessageApi, create_default_message_api
from learning_agent.model_provider import ModelRequest, ModelResponse, ProviderStatus
from learning_agent.prompt_runner import PromptRunner
from learning_agent.runtime_controller import AgentRuntimeController, InMemoryRuntimeTurnStore


class MessageApiTest(unittest.TestCase):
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
        self.assertEqual(len(payload["event_ids"]), 6)
        self.assertTrue(payload["workspace_projection"]["projection_updated"])
        self.assertEqual(payload["workspace_projection"]["snapshot"]["default_view"], "home")
        self.assertEqual(payload["workspace_projection"]["snapshot"]["default_lang"], "en")
        self.assertFalse(payload["duplicate"])

    def test_post_message_rejects_empty_text_before_turn(self) -> None:
        api = create_default_message_api()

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

    def test_post_message_rejects_ui_owned_action_type(self) -> None:
        api = create_default_message_api()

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
        self.assertEqual(len(store.events_for("conv-dup-http")), 6)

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


if __name__ == "__main__":
    unittest.main()

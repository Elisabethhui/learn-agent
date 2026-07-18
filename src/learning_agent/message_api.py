from __future__ import annotations

import json
from collections.abc import Set as AbstractSet
from dataclasses import asdict, is_dataclass
from datetime import datetime
from threading import Lock
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from .model_provider import FakeNoKeyModelProvider, ProviderStatus
from .prompt_runner import PromptRunner
from .runtime_controller import (
    AgentRuntimeController,
    AgentTurnResult,
    ConversationMessage,
    DetectedIntent,
    InMemoryRuntimeTurnStore,
    MessageCommand,
    RuntimeTurnStore,
    WorkspaceProjection,
)
from .runtime_persistence import VaultBackedRuntimeTurnStore


StartResponse = Callable[[str, list[tuple[str, str]]], None]


class MessageApi:
    def __init__(self, controller: AgentRuntimeController, turn_store: RuntimeTurnStore | None = None):
        self._controller = controller
        self._turn_store = turn_store
        self._seen_responses: set[tuple[str, str]] = set()
        self._turn_lock = Lock()

    def wsgi_app(self, environ: Mapping[str, Any], start_response: StartResponse) -> Iterable[bytes]:
        path = environ.get("PATH_INFO")
        method = environ.get("REQUEST_METHOD")
        if path == "/workspace":
            if method != "GET":
                return self._json_response(
                    start_response,
                    "405 Method Not Allowed",
                    {"error": "method_not_allowed", "message": "GET /workspace is required."},
                )
            return self._handle_workspace_read(environ, start_response)

        if path != "/message":
            return self._json_response(start_response, "404 Not Found", {"error": "not_found"})
        if method != "POST":
            return self._json_response(
                start_response,
                "405 Method Not Allowed",
                {"error": "method_not_allowed", "message": "POST /message is required."},
            )

        try:
            payload = _read_json_body(environ)
            command = _message_command_from_payload(payload)
            with self._turn_lock:
                conversation_key = command.conversation_id or "local-conversation"
                duplicate = self._is_duplicate(conversation_key, command.client_message_id)
                result = self._controller.handle_message(command)
                self._seen_responses.add((result.conversation_id, command.client_message_id))
            return self._json_response(
                start_response,
                "200 OK",
                _turn_result_payload(result, duplicate=duplicate),
            )
        except ValueError as exc:
            return self._json_response(
                start_response,
                "400 Bad Request",
                {"error": "validation_error", "message": str(exc)},
            )

    def _handle_workspace_read(
        self,
        environ: Mapping[str, Any],
        start_response: StartResponse,
    ) -> Iterable[bytes]:
        if self._turn_store is None:
            return self._json_response(
                start_response,
                "500 Internal Server Error",
                {"error": "store_unavailable", "message": "GET /workspace requires a readable runtime store."},
            )
        query = parse_qs(str(environ.get("QUERY_STRING") or ""), keep_blank_values=True)
        conversation_id = _optional_query_string(query, "conversation_id")
        lang = _optional_query_string(query, "lang") or "en"
        view = _optional_query_string(query, "view") or "home"
        with self._turn_lock:
            result = self._controller.read_workspace(
                conversation_id=conversation_id,
                lang=lang,
                view=view,
            )
        return self._json_response(
            start_response,
            "200 OK",
            {
                "conversation_id": result.conversation_id,
                "messages": [_message_payload(message) for message in result.messages],
                "workspace_projection": _workspace_projection_payload(result.workspace_projection),
                "provider_status": _provider_status_payload(result.provider_status),
                "runtime_status": result.runtime_status,
            },
        )

    def _is_duplicate(self, conversation_id: str, client_message_id: str) -> bool:
        if self._turn_store is not None:
            return self._turn_store.find_turn_by_client_message(conversation_id, client_message_id) is not None
        return (conversation_id, client_message_id) in self._seen_responses

    def _json_response(
        self,
        start_response: StartResponse,
        status: str,
        payload: Mapping[str, Any],
    ) -> Iterable[bytes]:
        body = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
        start_response(
            status,
            [
                ("Content-Type", "application/json"),
                ("Content-Length", str(len(body))),
            ],
        )
        return [body]


def create_default_message_api(store: RuntimeTurnStore | None = None) -> MessageApi:
    runtime_store = store or InMemoryRuntimeTurnStore()
    controller = AgentRuntimeController(
        store=runtime_store,
        prompt_runner=PromptRunner(FakeNoKeyModelProvider()),
    )
    return MessageApi(controller, runtime_store)


def create_vault_backed_message_api(root: str | Path) -> MessageApi:
    runtime_store = VaultBackedRuntimeTurnStore(root)
    controller = AgentRuntimeController(
        store=runtime_store,
        prompt_runner=PromptRunner(FakeNoKeyModelProvider()),
    )
    return MessageApi(controller, runtime_store)


def run_dev_server(host: str = "127.0.0.1", port: int = 4170) -> None:
    api = create_default_message_api()
    with make_server(host, port, api.wsgi_app) as server:
        server.serve_forever()


def _read_json_body(environ: Mapping[str, Any]) -> Mapping[str, Any]:
    try:
        content_length = int(str(environ.get("CONTENT_LENGTH") or "0"))
    except ValueError as exc:
        raise ValueError("CONTENT_LENGTH must be an integer") from exc
    raw_body = environ["wsgi.input"].read(content_length)
    try:
        payload = json.loads(raw_body.decode("utf-8") or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError("request body must be valid JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("request body must be a JSON object")
    return payload


def _message_command_from_payload(payload: Mapping[str, Any]) -> MessageCommand:
    if "action_type" in payload:
        raise ValueError("action_type is UI-owned and is not accepted by POST /message")
    text = _required_string(payload, "text")
    client_message_id = _required_string(payload, "client_message_id")
    conversation_id = payload.get("conversation_id")
    if conversation_id is not None and not isinstance(conversation_id, str):
        raise ValueError("conversation_id must be a string or null")
    return MessageCommand(
        conversation_id=conversation_id,
        client_message_id=client_message_id,
        text=text,
        lang=_required_string(payload, "lang"),
        view=_required_string(payload, "view"),
    )


def _required_string(payload: Mapping[str, Any], field_name: str) -> str:
    value = payload.get(field_name)
    if not isinstance(value, str):
        raise ValueError(f"{field_name} is required and must be a string")
    if not value.strip():
        raise ValueError(f"{field_name} is required and must not be blank")
    return value


def _optional_query_string(query: Mapping[str, list[str]], field_name: str) -> str | None:
    values = query.get(field_name)
    if not values:
        return None
    value = values[0]
    return value if value.strip() else None


def _turn_result_payload(result: AgentTurnResult, *, duplicate: bool) -> dict[str, Any]:
    return {
        "conversation_id": result.conversation_id,
        "user_message": _message_payload(result.user_message),
        "assistant_message": _message_payload(result.assistant_message),
        "detected_intent": _detected_intent_payload(result.detected_intent),
        "run_status": result.run_status,
        "provider_status": _provider_status_payload(result.provider_status),
        "event_ids": list(result.appended_event_ids),
        "workspace_projection": _workspace_projection_payload(result.workspace_projection),
        "duplicate": duplicate,
    }


def _message_payload(message: ConversationMessage) -> dict[str, Any]:
    return {
        "message_id": message.message_id,
        "conversation_id": message.conversation_id,
        "role": message.role,
        "text": message.text,
        "created_at": message.created_at.isoformat(),
        "client_message_id": message.client_message_id,
        "metadata": _jsonable(message.metadata),
    }


def _detected_intent_payload(intent: DetectedIntent) -> dict[str, Any]:
    return {
        "intent": intent.intent,
        "confidence": intent.confidence,
        "reason": intent.reason,
    }


def _provider_status_payload(status: ProviderStatus) -> dict[str, Any]:
    return {
        "mode": status.mode,
        "status": status.status,
        "summary": status.summary,
        "degraded": status.degraded,
    }


def _workspace_projection_payload(projection: WorkspaceProjection) -> dict[str, Any]:
    return {
        "projection_updated": projection.projection_updated,
        "signal": projection.signal,
        "snapshot": _jsonable(projection.snapshot),
    }


def _jsonable(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if is_dataclass(value) and not isinstance(value, type):
        return _jsonable(asdict(value))
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, AbstractSet):
        return [_jsonable(item) for item in sorted(value, key=str)]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


if __name__ == "__main__":
    run_dev_server()

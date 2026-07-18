from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Mapping

from .runtime_controller import (
    Conversation,
    ConversationMessage,
    RuntimeEventStore,
    RuntimeSession,
    RuntimeState,
    RuntimeStateStore,
    RuntimeTurnStore,
    StoredTurnRecord,
    TurnIdempotencyStore,
    InMemoryRuntimeTurnStore,
)
from .runtime_shell import RuntimeEvent
from .storage_contract import StorageZone, VaultLayout, build_vault_layout


class VaultBackedRuntimeTurnStore(InMemoryRuntimeTurnStore):
    def __init__(self, root: Path | str) -> None:
        super().__init__()
        self._vault_layout = build_vault_layout(Path(root))
        self._runtime_events_root = self._vault_layout.zone_path(StorageZone.EVENTS) / "runtime"
        self._messages_root = self._vault_layout.zone_path(StorageZone.EVENTS) / "conversations"
        self._runtime_state_root = self._vault_layout.zone_path(StorageZone.INDEXES) / "runtime-state"
        self._ensure_directories()
        self._reload_from_disk()

    @property
    def vault_layout(self) -> VaultLayout:
        return self._vault_layout

    def append_message(self, message: ConversationMessage) -> None:
        super().append_message(message)
        self._write_message_record(message)

    def append_event(self, conversation_id: str, event: RuntimeEvent) -> None:
        if any(existing.event_id == event.event_id for existing in self.events_for(conversation_id)):
            return
        super().append_event(conversation_id, event)
        self._append_event_record(conversation_id, event)

    def save_runtime_state(self, state: RuntimeState) -> None:
        super().save_runtime_state(state)
        self._write_runtime_state_record(state)

    def get_or_create_conversation(self, conversation_id: str | None, now: datetime) -> Conversation:
        conversation = super().get_or_create_conversation(conversation_id, now)
        self._write_conversation_record(conversation)
        return conversation

    def get_or_create_session(
        self,
        *,
        conversation_id: str,
        now: datetime,
        provider_mode: str,
    ) -> RuntimeSession:
        session = super().get_or_create_session(
            conversation_id=conversation_id,
            now=now,
            provider_mode=provider_mode,
        )
        self._write_session_record(session)
        return session

    def record_completed_turn(self, turn: StoredTurnRecord) -> None:
        super().record_completed_turn(turn)
        self._write_turn_record(turn)

    def record_user_message_for_client_message(self, message: ConversationMessage) -> None:
        super().record_user_message_for_client_message(message)
        self._write_message_record(message)

    def reload_from_disk(self) -> None:
        self._reload_from_disk()

    def _ensure_directories(self) -> None:
        for path in (
            self._messages_root,
            self._runtime_events_root,
            self._runtime_state_root,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def _reload_from_disk(self) -> None:
        self._conversations.clear()
        self._messages.clear()
        self._events.clear()
        self._sessions.clear()
        self._runtime_states.clear()
        self._turns.clear()
        self._user_messages_by_client_id.clear()
        self._active_conversation_id = None

        for conversation_file in sorted(self._messages_root.glob("*.md")):
            conversation, messages = _read_conversation_message_file(conversation_file)
            self._conversations[conversation.conversation_id] = conversation
            self._messages[conversation.conversation_id] = messages
            self._active_conversation_id = conversation.conversation_id

        for state_file in sorted(self._runtime_state_root.glob("*.json")):
            state = _read_runtime_state_file(state_file)
            self._runtime_states[state.conversation_id] = state

        for event_file in sorted(self._runtime_events_root.glob("**/*.jsonl")):
            conversation_id = event_file.parent.name
            for event in _read_jsonl_events(event_file):
                self._events[conversation_id] = self.events_for(conversation_id) + (event,)

        for conversation_id in self._messages:
            for message in self._messages[conversation_id]:
                if message.client_message_id is not None:
                    self._user_messages_by_client_id[(conversation_id, message.client_message_id)] = message.message_id

    def _conversation_record_path(self, conversation_id: str) -> Path:
        return self._messages_root / f"{conversation_id}.md"

    def _runtime_state_record_path(self, conversation_id: str) -> Path:
        return self._runtime_state_root / f"{conversation_id}.json"

    def _event_record_path(self, conversation_id: str, occurred_at: datetime) -> Path:
        day = occurred_at.date().isoformat()
        return self._runtime_events_root / conversation_id / f"{day}.jsonl"

    def _write_conversation_record(self, conversation: Conversation) -> None:
        path = self._conversation_record_path(conversation.conversation_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        messages = self.messages_for(conversation.conversation_id)
        payload = [
            _message_record_from_message(message)
            for message in messages
        ]
        frontmatter = {
            "conversation_id": conversation.conversation_id,
            "created_at": _to_iso(conversation.created_at),
            "updated_at": _to_iso(conversation.updated_at),
            "message_count": len(messages),
        }
        _write_markdown_record(path, frontmatter, json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2))

    def _write_message_record(self, message: ConversationMessage) -> None:
        path = self._conversation_record_path(message.conversation_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        current_messages = list(self.messages_for(message.conversation_id))
        payload = [_message_record_from_message(item) for item in current_messages]
        frontmatter = {
            "conversation_id": message.conversation_id,
            "created_at": _to_iso(current_messages[0].created_at if current_messages else message.created_at),
            "updated_at": _to_iso(message.created_at),
            "message_count": len(current_messages),
        }
        _write_markdown_record(path, frontmatter, json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2))

    def _write_runtime_state_record(self, state: RuntimeState) -> None:
        path = self._runtime_state_record_path(state.conversation_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_jsonable(asdict(state)), ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")

    def _write_session_record(self, session: RuntimeSession) -> None:
        # Sessions are runtime metadata that can be rebuilt from the conversation and state file.
        return

    def _write_turn_record(self, turn: StoredTurnRecord) -> None:
        # Turn records are kept in memory for idempotent replays; the durable boundary is
        # the conversation transcript + runtime event log.
        return

    def _append_event_record(self, conversation_id: str, event: RuntimeEvent) -> None:
        path = self._event_record_path(conversation_id, event.occurred_at)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(_jsonable(asdict(event)), ensure_ascii=False, sort_keys=True))
            handle.write("\n")


def _read_conversation_message_file(path: Path) -> tuple[Conversation, tuple[ConversationMessage, ...]]:
    raw_text = path.read_text(encoding="utf-8")
    frontmatter, body = _split_markdown_record(raw_text)
    conversation = Conversation(
        conversation_id=str(frontmatter["conversation_id"]),
        created_at=_parse_datetime(str(frontmatter["created_at"])),
        updated_at=_parse_datetime(str(frontmatter["updated_at"])),
    )
    message_payloads = json.loads(body or "[]")
    messages = tuple(_message_from_record(item) for item in message_payloads)
    return conversation, messages


def _read_runtime_state_file(path: Path) -> RuntimeState:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return RuntimeState(
        conversation_id=str(payload["conversation_id"]),
        phase=str(payload.get("phase", "target_clarification")),
        vague_target=payload.get("vague_target"),
        clarification_rounds=tuple(
            _clarification_round_from_record(item) for item in payload.get("clarification_rounds", [])
        ),
        stable_target=payload.get("stable_target"),
        candidate_targets=tuple(payload.get("candidate_targets", ())),
        recommended_target=payload.get("recommended_target"),
        metadata=dict(payload.get("metadata", {})),
    )


def _read_jsonl_events(path: Path) -> Iterable[RuntimeEvent]:
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        yield RuntimeEvent(
            event_id=str(payload["event_id"]),
            occurred_at=_parse_datetime(str(payload["occurred_at"])),
            event_type=str(payload["event_type"]),
            severity=str(payload["severity"]),
            actor=str(payload["actor"]),
            title=str(payload["title"]),
            summary=str(payload["summary"]),
            conversation_id=payload.get("conversation_id"),
            session_id=payload.get("session_id"),
            message_refs=tuple(payload.get("message_refs", ())),
            provenance_refs=tuple(payload.get("provenance_refs", ())),
            state_refs=tuple(payload.get("state_refs", ())),
            payload=dict(payload.get("payload", {})),
        )


def _message_record_from_message(message: ConversationMessage) -> dict[str, object]:
    return {
        "message_id": message.message_id,
        "conversation_id": message.conversation_id,
        "role": message.role,
        "text": message.text,
        "created_at": _to_iso(message.created_at),
        "client_message_id": message.client_message_id,
        "metadata": _jsonable(message.metadata),
    }


def _message_from_record(payload: Mapping[str, object]) -> ConversationMessage:
    return ConversationMessage(
        message_id=str(payload["message_id"]),
        conversation_id=str(payload["conversation_id"]),
        role=str(payload["role"]),
        text=str(payload["text"]),
        created_at=_parse_datetime(str(payload["created_at"])),
        client_message_id=payload.get("client_message_id"),
        metadata=dict(payload.get("metadata", {})),
    )


def _clarification_round_from_record(payload: Mapping[str, object]) -> object:
    from .target_intake import ClarificationRound

    return ClarificationRound(
        round_number=int(payload["round_number"]),
        question=str(payload["question"]),
        answer=str(payload["answer"]),
        is_clear=bool(payload["is_clear"]),
    )


def _write_markdown_record(path: Path, frontmatter: Mapping[str, object], body: str) -> None:
    frontmatter_text = "\n".join(f"{key}: {_frontmatter_value(value)}" for key, value in frontmatter.items())
    path.write_text(f"---\n{frontmatter_text}\n---\n\n{body}\n", encoding="utf-8")


def _split_markdown_record(text: str) -> tuple[dict[str, object], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("markdown record missing frontmatter")
    frontmatter_lines: list[str] = []
    body_lines: list[str] = []
    in_body = False
    for line in lines[1:]:
        if not in_body and line.strip() == "---":
            in_body = True
            continue
        if in_body:
            body_lines.append(line)
        else:
            frontmatter_lines.append(line)
    frontmatter: dict[str, object] = {}
    for line in frontmatter_lines:
        if not line.strip():
            continue
        key, value = line.split(":", 1)
        frontmatter[key.strip()] = _parse_frontmatter_value(value.strip())
    return frontmatter, "\n".join(body_lines).strip()


def _frontmatter_value(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return json.dumps(_jsonable(value), ensure_ascii=False, sort_keys=True)


def _parse_frontmatter_value(value: str) -> object:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def _jsonable(value: object) -> object:
    if isinstance(value, datetime):
        return _to_iso(value)
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    return value


def _to_iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

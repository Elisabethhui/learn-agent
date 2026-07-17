from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Literal, Mapping, Sequence
from uuid import NAMESPACE_URL, uuid4, uuid5

from .model_provider import (
    FakeNoKeyModelProvider,
    ProviderStatus,
)
from .prompt_runner import PromptJob, PromptJobMessage, PromptJobType, PromptRunFailure, PromptRunResult, PromptRunner
from .runtime_shell import RuntimeEvent
from .runtime_policy import LEARNING_RUNTIME_POLICY
from .target_intake import ClarificationRound, TargetClarificationResult, TargetClarifier
from .workspace_shell import WorkspaceConversationTurn, WorkspaceRuntimeStatusSnapshot, WorkspaceShellSnapshot


MessageRole = Literal["user", "assistant", "system"]
ConversationPhase = Literal[
    "target_clarification",
    "baseline",
    "learning",
    "checkpoint",
    "review",
    "target_revision",
    "general_support",
]
RunStatus = Literal["completed", "degraded", "queued_followup"]
NoKeyModelProvider = FakeNoKeyModelProvider


@dataclass(frozen=True)
class MessageCommand:
    conversation_id: str | None
    client_message_id: str
    text: str
    lang: str
    view: str


@dataclass(frozen=True)
class ConversationMessage:
    message_id: str
    conversation_id: str
    role: MessageRole
    text: str
    created_at: datetime
    client_message_id: str | None = None
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Conversation:
    conversation_id: str
    created_at: datetime
    updated_at: datetime
    title: str | None = None
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class RuntimeSession:
    session_id: str
    conversation_id: str
    created_at: datetime
    last_seen_at: datetime
    provider_mode: str
    runtime_status: str
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class RuntimeState:
    conversation_id: str
    phase: ConversationPhase = "target_clarification"
    vague_target: str | None = None
    clarification_rounds: tuple[ClarificationRound, ...] = ()
    stable_target: str | None = None
    candidate_targets: tuple[Mapping[str, object], ...] = ()
    recommended_target: Mapping[str, object] | None = None
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class DetectedIntent:
    intent: ConversationPhase
    confidence: float
    reason: str


@dataclass(frozen=True)
class WorkspaceProjection:
    snapshot: WorkspaceShellSnapshot
    projection_updated: bool
    signal: str


@dataclass(frozen=True)
class WorkspaceReadResult:
    conversation_id: str
    messages: tuple[ConversationMessage, ...]
    workspace_projection: WorkspaceProjection
    provider_status: ProviderStatus
    runtime_status: str


@dataclass(frozen=True)
class AgentTurnResult:
    conversation_id: str
    user_message: ConversationMessage
    assistant_message: ConversationMessage
    detected_intent: DetectedIntent
    run_status: RunStatus
    workspace_projection: WorkspaceProjection
    appended_event_ids: tuple[str, ...]
    provider_status: ProviderStatus


@dataclass(frozen=True)
class StoredTurnRecord:
    conversation_id: str
    client_message_id: str
    user_message_id: str
    assistant_message_id: str
    detected_intent: DetectedIntent
    run_status: RunStatus
    appended_event_ids: tuple[str, ...]
    provider_status: ProviderStatus
    lang: str
    view: str


class ConversationStore(ABC):
    @abstractmethod
    def get_or_create_conversation(self, conversation_id: str | None, now: datetime) -> Conversation:
        raise NotImplementedError

    @abstractmethod
    def active_conversation_id(self) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def mark_active_conversation(self, conversation_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def messages_for(self, conversation_id: str) -> tuple[ConversationMessage, ...]:
        raise NotImplementedError

    @abstractmethod
    def append_message(self, message: ConversationMessage) -> None:
        raise NotImplementedError

    @abstractmethod
    def find_message(self, conversation_id: str, message_id: str) -> ConversationMessage | None:
        raise NotImplementedError

    @abstractmethod
    def find_assistant_reply_to(
        self,
        conversation_id: str,
        user_message_id: str,
    ) -> ConversationMessage | None:
        raise NotImplementedError


class TurnIdempotencyStore(ABC):
    @abstractmethod
    def find_turn_by_client_message(
        self,
        conversation_id: str,
        client_message_id: str,
    ) -> StoredTurnRecord | None:
        raise NotImplementedError

    @abstractmethod
    def record_completed_turn(self, turn: StoredTurnRecord) -> None:
        raise NotImplementedError

    @abstractmethod
    def find_user_message_by_client_message(
        self,
        conversation_id: str,
        client_message_id: str,
    ) -> ConversationMessage | None:
        raise NotImplementedError

    @abstractmethod
    def record_user_message_for_client_message(self, message: ConversationMessage) -> None:
        raise NotImplementedError


class RuntimeEventStore(ABC):
    @abstractmethod
    def append_event(self, conversation_id: str, event: RuntimeEvent) -> None:
        raise NotImplementedError

    @abstractmethod
    def events_for(self, conversation_id: str) -> tuple[RuntimeEvent, ...]:
        raise NotImplementedError


class RuntimeSessionStore(ABC):
    @abstractmethod
    def get_or_create_session(
        self,
        *,
        conversation_id: str,
        now: datetime,
        provider_mode: str,
    ) -> RuntimeSession:
        raise NotImplementedError


class RuntimeStateStore(ABC):
    @abstractmethod
    def runtime_state_for(self, conversation_id: str) -> RuntimeState:
        raise NotImplementedError

    @abstractmethod
    def save_runtime_state(self, state: RuntimeState) -> None:
        raise NotImplementedError


class RuntimeTurnStore(ConversationStore, RuntimeEventStore, RuntimeSessionStore, TurnIdempotencyStore, RuntimeStateStore, ABC):
    pass


class InMemoryRuntimeTurnStore(RuntimeTurnStore):
    def __init__(self) -> None:
        self._conversations: dict[str, Conversation] = {}
        self._messages: dict[str, tuple[ConversationMessage, ...]] = {}
        self._events: dict[str, tuple[RuntimeEvent, ...]] = {}
        self._sessions: dict[str, RuntimeSession] = {}
        self._runtime_states: dict[str, RuntimeState] = {}
        self._turns: dict[tuple[str, str], StoredTurnRecord] = {}
        self._user_messages_by_client_id: dict[tuple[str, str], str] = {}
        self._active_conversation_id: str | None = None

    def get_or_create_conversation(self, conversation_id: str | None, now: datetime) -> Conversation:
        durable_id = conversation_id or self._active_conversation_id or "local-conversation"
        existing = self._conversations.get(durable_id)
        if existing:
            self.mark_active_conversation(existing.conversation_id)
            return existing
        conversation = Conversation(conversation_id=durable_id, created_at=now, updated_at=now)
        self._conversations[durable_id] = conversation
        self.mark_active_conversation(conversation.conversation_id)
        return conversation

    def active_conversation_id(self) -> str | None:
        return self._active_conversation_id

    def mark_active_conversation(self, conversation_id: str) -> None:
        self._active_conversation_id = conversation_id

    def messages_for(self, conversation_id: str) -> tuple[ConversationMessage, ...]:
        return self._messages.get(conversation_id, ())

    def append_message(self, message: ConversationMessage) -> None:
        self._messages[message.conversation_id] = self.messages_for(message.conversation_id) + (message,)
        conversation = self._conversations.get(message.conversation_id)
        if conversation:
            self._conversations[message.conversation_id] = replace(conversation, updated_at=message.created_at)

    def find_message(self, conversation_id: str, message_id: str) -> ConversationMessage | None:
        for message in self.messages_for(conversation_id):
            if message.message_id == message_id:
                return message
        return None

    def find_assistant_reply_to(
        self,
        conversation_id: str,
        user_message_id: str,
    ) -> ConversationMessage | None:
        for message in self.messages_for(conversation_id):
            if message.role == "assistant" and message.metadata.get("in_reply_to") == user_message_id:
                return message
        return None

    def find_turn_by_client_message(
        self,
        conversation_id: str,
        client_message_id: str,
    ) -> StoredTurnRecord | None:
        return self._turns.get((conversation_id, client_message_id))

    def record_completed_turn(self, turn: StoredTurnRecord) -> None:
        self._turns[(turn.conversation_id, turn.client_message_id)] = turn

    def find_user_message_by_client_message(
        self,
        conversation_id: str,
        client_message_id: str,
    ) -> ConversationMessage | None:
        message_id = self._user_messages_by_client_id.get((conversation_id, client_message_id))
        if message_id is None:
            return None
        return self.find_message(conversation_id, message_id)

    def record_user_message_for_client_message(self, message: ConversationMessage) -> None:
        if message.client_message_id is None:
            raise ValueError("user message client_message_id is required for idempotency")
        self._user_messages_by_client_id[(message.conversation_id, message.client_message_id)] = message.message_id

    def append_event(self, conversation_id: str, event: RuntimeEvent) -> None:
        if any(existing.event_id == event.event_id for existing in self.events_for(conversation_id)):
            return
        self._events[conversation_id] = self.events_for(conversation_id) + (event,)

    def events_for(self, conversation_id: str) -> tuple[RuntimeEvent, ...]:
        return self._events.get(conversation_id, ())

    def get_or_create_session(
        self,
        *,
        conversation_id: str,
        now: datetime,
        provider_mode: str,
    ) -> RuntimeSession:
        existing = self._sessions.get(conversation_id)
        if existing:
            updated = replace(existing, last_seen_at=now, provider_mode=provider_mode)
            self._sessions[conversation_id] = updated
            return updated
        session = RuntimeSession(
            session_id=f"session-{uuid4().hex}",
            conversation_id=conversation_id,
            created_at=now,
            last_seen_at=now,
            provider_mode=provider_mode,
            runtime_status="active",
        )
        self._sessions[conversation_id] = session
        return session

    def runtime_state_for(self, conversation_id: str) -> RuntimeState:
        return self._runtime_states.get(conversation_id, RuntimeState(conversation_id=conversation_id))

    def save_runtime_state(self, state: RuntimeState) -> None:
        self._runtime_states[state.conversation_id] = state


class WorkspaceProjector:
    def project(
        self,
        *,
        conversation_id: str,
        messages: Sequence[ConversationMessage],
        lang: str,
        view: str,
        provider_status: ProviderStatus,
        runtime_status: str = "active",
    ) -> WorkspaceProjection:
        shell_snapshot = WorkspaceShellSnapshot(
            default_view=_normalize_view(view),
            default_lang=_normalize_lang(lang),
            home=replace(
                WorkspaceShellSnapshot().home,
                conversation=tuple(_to_workspace_turn(message) for message in messages),
            ),
            runtime_status=WorkspaceRuntimeStatusSnapshot(
                conversation_id=conversation_id,
                runtime_status=runtime_status,
                provider_mode=provider_status.mode,
                provider_status=provider_status.status,
                provider_summary=provider_status.summary,
                degraded=provider_status.degraded,
            ),
        )
        return WorkspaceProjection(
            snapshot=shell_snapshot,
            projection_updated=True,
            signal=f"workspace.projection.updated:{conversation_id}:{provider_status.mode}",
        )


class AgentRuntimeController:
    def __init__(
        self,
        *,
        store: RuntimeTurnStore,
        prompt_runner: PromptRunner,
        projector: WorkspaceProjector | None = None,
        target_clarifier: TargetClarifier | None = None,
        now_provider=None,
    ):
        self._store = store
        self._prompt_runner = prompt_runner
        self._projector = projector or WorkspaceProjector()
        self._target_clarifier = target_clarifier or TargetClarifier()
        self._now_provider = now_provider or (lambda: datetime.now(timezone.utc))

    def handle_message(self, command: MessageCommand) -> AgentTurnResult:
        normalized_text = command.text.strip()
        if not normalized_text:
            raise ValueError("message text must contain non-whitespace content")
        if not command.client_message_id.strip():
            raise ValueError("client_message_id is required")

        conversation = self._store.get_or_create_conversation(command.conversation_id, self._now_provider())
        conversation_id = conversation.conversation_id
        duplicate_turn = self._store.find_turn_by_client_message(conversation_id, command.client_message_id)
        if duplicate_turn:
            return self._result_from_stored_turn(duplicate_turn)

        session = self._store.get_or_create_session(
            conversation_id=conversation_id,
            now=self._now_provider(),
            provider_mode="pending",
        )
        event_ids: list[str] = []
        user_message = self._store.find_user_message_by_client_message(conversation_id, command.client_message_id)
        if user_message is None:
            user_message = self._message(
                conversation_id=conversation_id,
                role="user",
                text=normalized_text,
                client_message_id=command.client_message_id,
                metadata={"lang": command.lang, "view": command.view},
            )
            self._store.append_message(user_message)
            self._store.record_user_message_for_client_message(user_message)
        event_ids.append(
            self._append_event(
                conversation_id,
                "message.received",
                "Message received",
                "A user message was accepted through the runtime controller.",
                {"message_id": user_message.message_id, "client_message_id": command.client_message_id},
                session_id=session.session_id,
                message_refs=(user_message.message_id,),
                event_key=_turn_event_key(conversation_id, command.client_message_id, "message.received"),
            )
        )

        messages_before_reply = self._store.messages_for(conversation_id)
        state_before = self._store.runtime_state_for(conversation_id)
        detected_intent = self._route_phase(state_before, normalized_text)
        event_ids.append(
            self._append_event(
                conversation_id,
                "controller.phase_routed",
                "Conversation phase routed",
                "The controller routed the message using server-owned conversation phase.",
                {
                    "message_id": user_message.message_id,
                    "phase_before": state_before.phase,
                    "detected_intent": detected_intent.intent,
                    "confidence": detected_intent.confidence,
                    "reason": detected_intent.reason,
                },
                session_id=session.session_id,
                message_refs=(user_message.message_id,),
                event_key=_turn_event_key(conversation_id, command.client_message_id, "controller.phase_routed"),
            )
        )

        state_after, clarification_outcome = self._apply_phase_message(
            state=state_before,
            user_text=normalized_text,
            messages=messages_before_reply,
        )
        self._store.save_runtime_state(state_after)
        if clarification_outcome is not None:
            event_ids.append(
                self._append_event(
                    conversation_id,
                    "target_clarification.outcome",
                    "Target clarification outcome",
                    "The target clarification policy produced a deterministic outcome.",
                    {
                        "phase_before": state_before.phase,
                        "phase_after": state_after.phase,
                        "status": clarification_outcome.status,
                        "rounds_used": clarification_outcome.rounds_used,
                        "max_rounds": LEARNING_RUNTIME_POLICY.clarification.max_rounds,
                        "stable_target": clarification_outcome.stable_target,
                        "candidate_targets": tuple(candidate.label for candidate in clarification_outcome.candidates),
                        "recommended_target": clarification_outcome.recommended_target.label
                        if clarification_outcome.recommended_target is not None
                        else None,
                    },
                    session_id=session.session_id,
                    message_refs=(user_message.message_id,),
                    event_key=_turn_event_key(
                        conversation_id,
                        command.client_message_id,
                        "target_clarification.outcome",
                    ),
                )
            )
        event_ids.append(
            self._append_event(
                conversation_id,
                "prompt.run.started",
                "Prompt run started",
                "The prompt runner seam started a short assistant turn.",
                {"message_id": user_message.message_id, "intent": detected_intent.intent},
                session_id=session.session_id,
                message_refs=(user_message.message_id,),
                event_key=_turn_event_key(conversation_id, command.client_message_id, "prompt.run.started"),
            )
        )

        prompt_job = self._prompt_job_for_turn(
            detected_intent=detected_intent,
            user_text=normalized_text,
            messages=messages_before_reply,
            lang=command.lang,
            view=command.view,
            runtime_state=state_after,
            clarification_outcome=clarification_outcome,
        )
        fallback_generated = False
        try:
            prompt_result = self._prompt_runner.run(prompt_job)
            event_ids.append(
                self._append_event(
                    conversation_id,
                    "model.call.completed",
                    "Model call completed",
                    "The model provider seam completed the generation path.",
                    {
                        "provider_mode": prompt_result.provider_status.mode,
                        "provider_status": prompt_result.provider_status.status,
                        "prompt_result_intent": prompt_result.intent,
                        "prompt_result_confidence": prompt_result.confidence,
                        "usage": dict(prompt_result.usage),
                        "structured_payload": dict(prompt_result.structured_payload)
                        if prompt_result.structured_payload is not None
                        else None,
                    },
                    session_id=session.session_id,
                    message_refs=(user_message.message_id,),
                    event_key=_turn_event_key(conversation_id, command.client_message_id, "model.call.completed"),
                )
            )
        except PromptRunFailure as failure:
            fallback_generated = True
            event_ids.append(
                self._append_event(
                    conversation_id,
                    "model.call.failed",
                    "Model call failed",
                    "The model or typed parsing path failed; the controller will append a fallback reply.",
                    {
                        "provider_mode": failure.provider_status.mode,
                        "provider_status": failure.provider_status.status,
                        "failure_kind": failure.kind,
                        "error": failure.raw_error,
                    },
                    session_id=session.session_id,
                    message_refs=(user_message.message_id,),
                    event_key=_turn_event_key(conversation_id, command.client_message_id, "model.call.failed"),
                    severity="error",
                )
            )
            prompt_result = _fallback_prompt_result(
                detected_intent=detected_intent,
                provider_status=failure.provider_status,
                lang=command.lang,
            )
        session = self._store.get_or_create_session(
            conversation_id=conversation_id,
            now=self._now_provider(),
            provider_mode=prompt_result.provider_status.mode,
        )

        assistant_message = self._store.find_assistant_reply_to(conversation_id, user_message.message_id)
        if assistant_message is None:
            assistant_message = self._message(
                conversation_id=conversation_id,
                role="assistant",
                text=prompt_result.reply_text,
                client_message_id=None,
                metadata={
                    "detected_intent": detected_intent.intent,
                    "conversation_phase": state_after.phase,
                    "prompt_result_intent": prompt_result.intent,
                    "prompt_result_confidence": prompt_result.confidence,
                    "provider_mode": prompt_result.provider_status.mode,
                    "fallback_generated": fallback_generated,
                    "in_reply_to": user_message.message_id,
                    **_clarification_metadata(clarification_outcome),
                },
            )
            self._store.append_message(assistant_message)
        event_ids.append(
            self._append_event(
                conversation_id,
                "agent.reply.fallback_generated" if fallback_generated else "agent.reply.generated",
                "Fallback assistant reply generated" if fallback_generated else "Assistant reply generated",
                (
                    "The controller appended a conservative fallback assistant message for the user-facing transcript."
                    if fallback_generated
                    else "The controller appended one assistant message for the user-facing transcript."
                ),
                {
                    "message_id": assistant_message.message_id,
                    "in_reply_to": user_message.message_id,
                    "provider_mode": prompt_result.provider_status.mode,
                },
                session_id=session.session_id,
                message_refs=(user_message.message_id, assistant_message.message_id),
                event_key=_turn_event_key(
                    conversation_id,
                    command.client_message_id,
                    "agent.reply.fallback_generated" if fallback_generated else "agent.reply.generated",
                ),
            )
        )

        projection = self._projector.project(
            conversation_id=conversation_id,
            messages=self._store.messages_for(conversation_id),
            lang=command.lang,
            view=command.view,
            provider_status=prompt_result.provider_status,
        )
        event_ids.append(
            self._append_event(
                conversation_id,
                "workspace.projection.updated",
                "Workspace projection updated",
                "The workspace projection was refreshed without rendering HTML.",
                {"signal": projection.signal},
                session_id=session.session_id,
                message_refs=(user_message.message_id, assistant_message.message_id),
                event_key=_turn_event_key(conversation_id, command.client_message_id, "workspace.projection.updated"),
            )
        )

        run_status: RunStatus = "degraded" if prompt_result.provider_status.degraded else "completed"
        self._store.record_completed_turn(
            StoredTurnRecord(
                conversation_id=conversation_id,
                client_message_id=command.client_message_id,
                user_message_id=user_message.message_id,
                assistant_message_id=assistant_message.message_id,
                detected_intent=detected_intent,
                run_status=run_status,
                appended_event_ids=tuple(event_ids),
                provider_status=prompt_result.provider_status,
                lang=command.lang,
                view=command.view,
            )
        )
        return AgentTurnResult(
            conversation_id=conversation_id,
            user_message=user_message,
            assistant_message=assistant_message,
            detected_intent=detected_intent,
            run_status=run_status,
            workspace_projection=projection,
            appended_event_ids=tuple(event_ids),
            provider_status=prompt_result.provider_status,
        )

    def read_workspace(
        self,
        *,
        conversation_id: str | None,
        lang: str,
        view: str,
        recent_limit: int = 20,
    ) -> WorkspaceReadResult:
        conversation = self._store.get_or_create_conversation(conversation_id, self._now_provider())
        provider_status = _provider_status_from_events(self._store.events_for(conversation.conversation_id))
        session = self._store.get_or_create_session(
            conversation_id=conversation.conversation_id,
            now=self._now_provider(),
            provider_mode=provider_status.mode,
        )
        messages = self._store.messages_for(conversation.conversation_id)[-recent_limit:]
        projection = self._projector.project(
            conversation_id=conversation.conversation_id,
            messages=messages,
            lang=lang,
            view=view,
            provider_status=provider_status,
            runtime_status=session.runtime_status,
        )
        return WorkspaceReadResult(
            conversation_id=conversation.conversation_id,
            messages=messages,
            workspace_projection=projection,
            provider_status=provider_status,
            runtime_status=session.runtime_status,
        )

    def _result_from_stored_turn(self, turn: StoredTurnRecord) -> AgentTurnResult:
        user_message = self._store.find_message(turn.conversation_id, turn.user_message_id)
        assistant_message = self._store.find_message(turn.conversation_id, turn.assistant_message_id)
        if user_message is None or assistant_message is None:
            raise RuntimeError("stored idempotency record references missing messages")
        projection = self._projector.project(
            conversation_id=turn.conversation_id,
            messages=self._store.messages_for(turn.conversation_id),
            lang=turn.lang,
            view=turn.view,
            provider_status=turn.provider_status,
        )
        return AgentTurnResult(
            conversation_id=turn.conversation_id,
            user_message=user_message,
            assistant_message=assistant_message,
            detected_intent=turn.detected_intent,
            run_status=turn.run_status,
            workspace_projection=projection,
            appended_event_ids=turn.appended_event_ids,
            provider_status=turn.provider_status,
        )

    def _message(
        self,
        *,
        conversation_id: str,
        role: MessageRole,
        text: str,
        client_message_id: str | None,
        metadata: Mapping[str, object],
    ) -> ConversationMessage:
        return ConversationMessage(
            message_id=f"msg-{uuid4().hex}",
            conversation_id=conversation_id,
            role=role,
            text=text,
            created_at=self._now_provider(),
            client_message_id=client_message_id,
            metadata=metadata,
        )

    def _append_event(
        self,
        conversation_id: str,
        event_type: str,
        title: str,
        summary: str,
        payload: Mapping[str, object],
        *,
        session_id: str | None = None,
        message_refs: tuple[str, ...] = (),
        event_key: str | None = None,
        severity: str = "info",
    ) -> str:
        event_id = event_key or f"evt-{uuid4().hex}"
        self._store.append_event(
            conversation_id,
            RuntimeEvent(
                event_id=event_id,
                occurred_at=self._now_provider(),
                event_type=event_type,
                severity=severity,
                actor="runtime-controller",
                title=title,
                summary=summary,
                conversation_id=conversation_id,
                session_id=session_id,
                message_refs=message_refs,
                state_refs=(f"conversation:{conversation_id}",),
                payload=payload,
            ),
        )
        return event_id

    def _prompt_job_for_turn(
        self,
        *,
        detected_intent: DetectedIntent,
        user_text: str,
        messages: Sequence[ConversationMessage],
        lang: str,
        view: str,
        runtime_state: RuntimeState,
        clarification_outcome: TargetClarificationResult | None,
    ) -> PromptJob:
        context: dict[str, object] = {}
        job_type = _prompt_job_type_for_intent(detected_intent.intent)
        if clarification_outcome is not None:
            clarification = clarification_outcome
            job_type = (
                "candidate_target_explanation"
                if clarification.status == "candidate_fallback"
                else "target_clarification_reply"
            )
            context = {
                "clarification_status": clarification.status,
                "rounds_used": clarification.rounds_used,
                "max_rounds": LEARNING_RUNTIME_POLICY.clarification.max_rounds,
                "vague_target": runtime_state.vague_target,
                "stable_target": clarification.stable_target,
                "candidate_targets": tuple(
                    {
                        "label": candidate.label,
                        "rationale": candidate.rationale,
                        "confidence": candidate.confidence,
                    }
                    for candidate in clarification.candidates
                ),
                "recommended_target": clarification.recommended_target.label
                if clarification.recommended_target is not None
                else None,
                "recommendation_reason": clarification.recommendation_reason,
            }
        return PromptJob(
            job_type=job_type,
            intent=detected_intent.intent,
            confidence=detected_intent.confidence,
            user_text=user_text,
            lang=lang,
            view=view,
            recent_messages=tuple(_to_prompt_job_message(message) for message in messages),
            context=context,
        )

    def _route_phase(self, state: RuntimeState, user_text: str) -> DetectedIntent:
        if state.phase == "target_clarification" and state.vague_target is not None:
            return DetectedIntent(
                intent="target_clarification",
                confidence=0.88,
                reason="conversation phase is target_clarification; user message is treated as a clarification answer",
            )
        return _detect_intent(user_text)

    def _apply_phase_message(
        self,
        *,
        state: RuntimeState,
        user_text: str,
        messages: Sequence[ConversationMessage],
    ) -> tuple[RuntimeState, TargetClarificationResult | None]:
        starts_target_clarification = _detect_intent(user_text).intent == "target_clarification"
        has_active_target_clarification = state.phase == "target_clarification" and state.vague_target is not None
        if not has_active_target_clarification and not starts_target_clarification:
            return state, None

        vague_target = state.vague_target or user_text
        rounds = state.clarification_rounds
        if state.vague_target is not None:
            rounds = rounds + (
                ClarificationRound(
                    round_number=len(rounds) + 1,
                    question=_last_assistant_text(messages) or "What learning target should I optimize for?",
                    answer=user_text,
                    is_clear=_is_clear_target_answer(user_text),
                ),
            )
        clarification = self._target_clarifier.resolve(vague_target, rounds)
        phase_after: ConversationPhase = state.phase
        stable_target = state.stable_target
        if clarification.status == "stable" and clarification.stable_target is not None:
            phase_after = "baseline"
            stable_target = clarification.stable_target
        elif clarification.status == "candidate_fallback" and clarification.recommended_target is not None:
            stable_target = clarification.recommended_target.label

        return (
            replace(
                state,
                phase=phase_after,
                vague_target=vague_target,
                clarification_rounds=rounds,
                stable_target=stable_target,
                candidate_targets=tuple(
                    {
                        "label": candidate.label,
                        "rationale": candidate.rationale,
                        "confidence": candidate.confidence,
                    }
                    for candidate in clarification.candidates
                ),
                recommended_target=(
                    {
                        "label": clarification.recommended_target.label,
                        "rationale": clarification.recommended_target.rationale,
                        "confidence": clarification.recommended_target.confidence,
                    }
                    if clarification.recommended_target is not None
                    else None
                ),
                metadata={
                    **dict(state.metadata),
                    "clarification_status": clarification.status,
                    "clarification_rounds_used": clarification.rounds_used,
                },
            ),
            clarification,
        )


def _detect_intent(text: str) -> DetectedIntent:
    normalized = text.lower()
    if _contains_any(normalized, ("target", "goal", "learn", "学习", "目标")):
        return DetectedIntent(
            intent="target_clarification",
            confidence=0.74,
            reason="message asks about a learning goal or target",
        )
    if _contains_any(normalized, ("baseline", "level", "基础", "水平")):
        return DetectedIntent(intent="baseline", confidence=0.68, reason="message asks about current level")
    if _contains_any(normalized, ("checkpoint", "quiz", "test", "检查", "测验")):
        return DetectedIntent(intent="checkpoint", confidence=0.66, reason="message asks for assessment")
    if _contains_any(normalized, ("review", "复习")):
        return DetectedIntent(intent="review", confidence=0.66, reason="message asks for review")
    return DetectedIntent(intent="general_support", confidence=0.55, reason="default conversation support intent")


def _is_clear_target_answer(text: str) -> bool:
    normalized = text.strip().lower()
    if len(normalized.split()) >= 6:
        return True
    return _contains_any(normalized, ("so that", "by building", "project", "工作", "项目", "为了", "用来", "能够"))


def _last_assistant_text(messages: Sequence[ConversationMessage]) -> str | None:
    for message in reversed(messages):
        if message.role == "assistant":
            return message.text
    return None


def _clarification_metadata(clarification: TargetClarificationResult | None) -> dict[str, object]:
    if clarification is None:
        return {}
    return {
        "clarification_status": clarification.status,
        "clarification_rounds_used": clarification.rounds_used,
        "stable_target": clarification.stable_target,
        "candidate_targets": tuple(candidate.label for candidate in clarification.candidates),
        "recommended_target": clarification.recommended_target.label
        if clarification.recommended_target is not None
        else None,
    }


def _fallback_prompt_result(
    *,
    detected_intent: DetectedIntent,
    provider_status: ProviderStatus,
    lang: str,
) -> PromptRunResult:
    if _normalize_lang(lang) == "zh":
        reply_text = "当前模型路径不可用，但你的消息已经保存。我们可以先用保守回复继续推进。"
    else:
        reply_text = "The model path is unavailable, but your message was saved. We can continue with a conservative reply."
    return PromptRunResult(
        intent=detected_intent.intent,
        confidence=min(detected_intent.confidence, 0.4),
        reply_text=reply_text,
        provider_status=ProviderStatus(
            mode=provider_status.mode,
            status="degraded" if provider_status.status != "failed" else "failed",
            summary=provider_status.summary,
            degraded=True,
        ),
        usage={},
        structured_payload={
            "intent": detected_intent.intent,
            "confidence": min(detected_intent.confidence, 0.4),
            "reply_text": reply_text,
            "provider_status": {
                "mode": provider_status.mode,
                "status": provider_status.status,
                "degraded": True,
            },
            "fallback_generated": True,
        },
    )


def _to_workspace_turn(message: ConversationMessage) -> WorkspaceConversationTurn:
    if message.role == "user":
        zh_speaker = "你"
        en_speaker = "You"
    elif message.role == "assistant":
        zh_speaker = "学习助手"
        en_speaker = "Learning agent"
    else:
        zh_speaker = "系统"
        en_speaker = "System"
    return WorkspaceConversationTurn(
        role=message.role,
        zh_speaker=zh_speaker,
        en_speaker=en_speaker,
        zh_text=message.text,
        en_text=message.text,
    )


def _to_prompt_job_message(message: ConversationMessage) -> PromptJobMessage:
    return PromptJobMessage(
        role=message.role,
        text=message.text,
        metadata={
            "message_id": message.message_id,
            "conversation_id": message.conversation_id,
            "client_message_id": message.client_message_id,
            **dict(message.metadata),
        },
    )


def _prompt_job_type_for_intent(intent: ConversationPhase) -> PromptJobType:
    return {
        "target_clarification": "target_clarification_reply",
        "baseline": "baseline_reply",
        "learning": "learning_step_reply",
        "checkpoint": "checkpoint_reply",
        "review": "review_reply",
        "target_revision": "target_revision_reply",
        "general_support": "general_support_reply",
    }[intent]


def _normalize_lang(lang: str) -> str:
    return lang if lang in {"zh", "en"} else "zh"


def _normalize_view(view: str) -> str:
    return view if view in {"home", "materials", "path", "history", "settings"} else "home"


def _default_read_provider_status() -> ProviderStatus:
    return ProviderStatus(
        mode="no-key",
        status="completed",
        summary="No API key configured; deterministic fake provider is available for runtime turns.",
    )


def _provider_status_from_events(events: Sequence[RuntimeEvent]) -> ProviderStatus:
    for event in reversed(events):
        if event.event_type == "model.call.completed":
            status = str(event.payload.get("provider_status") or "completed")
            mode = str(event.payload.get("provider_mode") or "unknown")
            degraded = status == "degraded"
            return ProviderStatus(
                mode=mode,
                status="degraded" if degraded else "completed",
                summary=(
                    "Latest model provider call was degraded; the workspace is showing the stored runtime status."
                    if degraded
                    else f"Latest model provider call completed through {mode} mode."
                ),
                degraded=degraded,
            )
        if event.event_type == "model.call.failed":
            mode = str(event.payload.get("provider_mode") or "unknown")
            return ProviderStatus(
                mode=mode,
                status="failed",
                summary="Latest model provider call failed; fallback runtime state is visible in the workspace.",
                degraded=True,
            )
        if event.event_type == "agent.reply.fallback_generated":
            mode = str(event.payload.get("provider_mode") or "unknown")
            return ProviderStatus(
                mode=mode,
                status="degraded",
                summary="Latest assistant reply used a fallback path.",
                degraded=True,
            )
    return _default_read_provider_status()


def _turn_event_key(conversation_id: str, client_message_id: str, event_type: str) -> str:
    return f"evt-{uuid5(NAMESPACE_URL, f'{conversation_id}:{client_message_id}:{event_type}').hex}"


def _contains_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(needle in text for needle in needles)

from __future__ import annotations

from collections.abc import Mapping as AbstractMapping
from dataclasses import dataclass, field
from typing import Literal, Mapping

from .model_provider import ModelConfig, ModelProvider, ModelRequest, ProviderMessage, ProviderStatus, ResponseSchema


PromptJobType = Literal[
    "target_clarification_reply",
    "candidate_target_explanation",
    "baseline_reply",
    "learning_step_reply",
    "checkpoint_reply",
    "review_reply",
    "target_revision_reply",
    "general_support_reply",
    "fallback_reply",
]
PromptIntent = Literal[
    "target_clarification",
    "baseline",
    "learning",
    "checkpoint",
    "review",
    "target_revision",
    "general_support",
]
PromptRole = Literal["user", "assistant", "system"]
PromptFailureKind = Literal["provider_failure", "parse_failure"]


@dataclass(frozen=True)
class PromptJobMessage:
    role: PromptRole
    text: str
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class PromptJob:
    job_type: PromptJobType
    intent: PromptIntent
    confidence: float
    user_text: str
    lang: str
    view: str
    recent_messages: tuple[PromptJobMessage, ...] = ()
    context: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class PromptRunResult:
    intent: PromptIntent
    confidence: float
    reply_text: str
    provider_status: ProviderStatus
    usage: Mapping[str, int]
    structured_payload: Mapping[str, object] | None = None

    @property
    def assistant_text(self) -> str:
        return self.reply_text


@dataclass(frozen=True)
class PromptRunFailure(Exception):
    kind: PromptFailureKind
    message: str
    provider_status: ProviderStatus
    raw_error: str | None = None

    def __str__(self) -> str:
        return self.message


class PromptRunner:
    def __init__(
        self,
        provider: ModelProvider,
        *,
        model_config: ModelConfig | None = None,
    ):
        self._provider = provider
        self._model_config = model_config or ModelConfig(model="fake-no-key")
        self.runs = 0

    def run(self, job: PromptJob) -> PromptRunResult:
        self.runs += 1
        request = ModelRequest(
            messages=_provider_messages_for(job),
            config=self._model_config,
            response_schema=_response_schema_for(job),
            metadata={
                "prompt_job_type": job.job_type,
                "lang": _normalize_lang(job.lang),
                "view": _normalize_view(job.view),
            },
        )
        try:
            response = self._provider.generate(request)
        except Exception as exc:
            raise PromptRunFailure(
                kind="provider_failure",
                message="model provider failed during prompt generation",
                provider_status=ProviderStatus(
                    mode=self._model_config.model,
                    status="failed",
                    summary="Model provider failed; fallback reply is required.",
                    degraded=True,
                ),
                raw_error=str(exc),
            ) from exc
        if request.response_schema is not None:
            _validate_structured_payload(response.structured_payload, response.provider_status)
        if response.provider_status.status == "failed":
            raise PromptRunFailure(
                kind="provider_failure",
                message="model provider returned a failed status",
                provider_status=response.provider_status,
                raw_error=None,
            )
        payload = response.structured_payload
        parsed_intent = _string_payload_value(payload, "intent") or job.intent
        parsed_confidence = _float_payload_value(payload, "confidence")
        parsed_reply_text = _string_payload_value(payload, "reply_text")
        return PromptRunResult(
            intent=parsed_intent if parsed_intent in _PROMPT_INTENTS else job.intent,
            confidence=parsed_confidence if parsed_confidence is not None else job.confidence,
            reply_text=parsed_reply_text or response.text,
            provider_status=response.provider_status,
            usage=response.usage,
            structured_payload=response.structured_payload,
        )


def _provider_messages_for(job: PromptJob) -> tuple[ProviderMessage, ...]:
    system_text = _system_prompt_for(job)
    provider_messages: list[ProviderMessage] = [
        ProviderMessage(
            role="system",
            text=system_text,
            metadata={
                "prompt_job_type": job.job_type,
                "result_contract": "typed_prompt_result",
            },
        )
    ]
    provider_messages.extend(
        ProviderMessage(role=message.role, text=message.text, metadata=message.metadata)
        for message in job.recent_messages
    )
    provider_messages.append(
        ProviderMessage(
            role="user",
            text=job.user_text,
            metadata={
                "prompt_job_input": True,
                "context": dict(job.context),
            },
        )
    )
    return tuple(provider_messages)


def _system_prompt_for(job: PromptJob) -> str:
    base = {
        "target_clarification_reply": "Generate one concise target-clarification reply. Ask for the smallest missing detail.",
        "candidate_target_explanation": "Explain candidate learning targets and recommend one in concise user-facing language.",
        "baseline_reply": "Generate a baseline-intake reply that prepares a lightweight diagnostic next step.",
        "learning_step_reply": "Generate one small, verifiable learning step.",
        "checkpoint_reply": "Generate a lightweight checkpoint reply.",
        "review_reply": "Generate a review-focused support reply.",
        "target_revision_reply": "Generate a target-revision reply that compares old and new goals before changing course.",
        "general_support_reply": "Generate a helpful conversational support reply.",
        "fallback_reply": "Generate a conservative fallback reply that preserves continuity.",
    }[job.job_type]
    return (
        f"{base} Return typed result fields intent={job.intent}, confidence, reply_text, "
        "and provider_status. Do not decide runtime policy, conversation phase, or clarification limits."
    )


def _response_schema_for(job: PromptJob) -> ResponseSchema | None:
    if job.job_type == "general_support_reply":
        return None
    return ResponseSchema(
        name="typed_prompt_result",
        schema={
            "type": "object",
            "properties": {
                "intent": {"type": "string"},
                "confidence": {"type": "number"},
                "reply_text": {"type": "string"},
                "provider_status": {"type": "object"},
            },
            "required": ["intent", "confidence", "reply_text", "provider_status"],
        },
    )


def _string_payload_value(payload: Mapping[str, object] | None, key: str) -> str | None:
    if payload is None:
        return None
    value = payload.get(key)
    return value if isinstance(value, str) else None


def _float_payload_value(payload: Mapping[str, object] | None, key: str) -> float | None:
    if payload is None:
        return None
    value = payload.get(key)
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _validate_structured_payload(payload: Mapping[str, object] | None, provider_status: ProviderStatus) -> None:
    if payload is None:
        raise PromptRunFailure(
            kind="parse_failure",
            message="model response did not include the required structured payload",
            provider_status=ProviderStatus(
                mode=provider_status.mode,
                status="degraded",
                summary="Model response could not be parsed; fallback reply is required.",
                degraded=True,
            ),
        )
    required_types = {
        "intent": str,
        "confidence": (int, float),
        "reply_text": str,
        "provider_status": AbstractMapping,
    }
    for key, expected_type in required_types.items():
        if not isinstance(payload.get(key), expected_type):
            raise PromptRunFailure(
                kind="parse_failure",
                message=f"model response structured payload is missing or invalid: {key}",
                provider_status=ProviderStatus(
                    mode=provider_status.mode,
                    status="degraded",
                    summary="Model response could not be parsed; fallback reply is required.",
                    degraded=True,
                ),
            )


def _normalize_lang(lang: str) -> str:
    return lang if lang in {"zh", "en"} else "zh"


def _normalize_view(view: str) -> str:
    return view if view in {"home", "materials", "path", "history", "settings"} else "home"


_PROMPT_INTENTS = {
    "target_clarification",
    "baseline",
    "learning",
    "checkpoint",
    "review",
    "target_revision",
    "general_support",
}

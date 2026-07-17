from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Literal, Mapping


ProviderRole = Literal["user", "assistant", "system"]
ProviderStatusCode = Literal["completed", "degraded", "failed"]


@dataclass(frozen=True)
class ProviderMessage:
    role: ProviderRole
    text: str
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelConfig:
    model: str
    temperature: float = 0.0
    max_output_tokens: int | None = None
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ResponseSchema:
    name: str
    schema: Mapping[str, object]


@dataclass(frozen=True)
class ProviderStatus:
    mode: str
    status: ProviderStatusCode
    summary: str
    degraded: bool = False


@dataclass(frozen=True)
class DegradationMetadata:
    reason: str
    retryable: bool = False
    raw_error: str | None = None


@dataclass(frozen=True)
class ModelRequest:
    messages: tuple[ProviderMessage, ...]
    config: ModelConfig
    response_schema: ResponseSchema | None = None
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelResponse:
    text: str
    provider_status: ProviderStatus
    structured_payload: Mapping[str, object] | None = None
    usage: Mapping[str, int] = field(default_factory=dict)
    degradation: DegradationMetadata | None = None


class ModelProvider(ABC):
    @abstractmethod
    def generate(self, request: ModelRequest) -> ModelResponse:
        raise NotImplementedError


class FakeNoKeyModelProvider(ModelProvider):
    def __init__(self) -> None:
        self.calls = 0
        self.requests: list[ModelRequest] = []

    def generate(self, request: ModelRequest) -> ModelResponse:
        self.calls += 1
        self.requests.append(request)
        prompt_job_type = str(request.metadata.get("prompt_job_type", "general_support_reply"))
        lang = str(request.metadata.get("lang", "zh"))
        user_text = _latest_user_text(request.messages)
        context = _latest_user_context(request.messages)
        text = _fake_text(prompt_job_type=prompt_job_type, lang=lang, user_text=user_text, context=context)
        structured_payload = {
            "prompt_job_type": prompt_job_type,
            "provider_mode": "no-key",
            "deterministic": True,
            "intent": _intent_for_prompt_job_type(prompt_job_type),
            "confidence": 0.72 if prompt_job_type != "general_support_reply" else 0.55,
            "reply_text": text,
            "provider_status": {"mode": "no-key", "status": "completed"},
        }
        if request.response_schema is not None:
            structured_payload = {
                **structured_payload,
                "schema_name": request.response_schema.name,
            }
        return ModelResponse(
            text=text,
            structured_payload=structured_payload,
            provider_status=ProviderStatus(
                mode="no-key",
                status="completed",
                summary="No API key configured; deterministic fake provider handled the model request.",
            ),
            usage={"prompt_tokens": 0, "completion_tokens": 0},
        )


NoKeyModelProvider = FakeNoKeyModelProvider


def _latest_user_text(messages: tuple[ProviderMessage, ...]) -> str:
    for message in reversed(messages):
        if message.role == "user":
            return message.text
    return messages[-1].text if messages else ""


def _latest_user_context(messages: tuple[ProviderMessage, ...]) -> Mapping[str, object]:
    for message in reversed(messages):
        if message.role == "user":
            context = message.metadata.get("context")
            return context if isinstance(context, Mapping) else {}
    return {}


def _fake_text(*, prompt_job_type: str, lang: str, user_text: str, context: Mapping[str, object]) -> str:
    if prompt_job_type == "candidate_target_explanation":
        return _candidate_target_text(lang=lang, user_text=user_text, context=context)
    if lang == "zh":
        replies = {
            "target_clarification_reply": f"我已收到：{user_text}。我们先把学习目标整理成一个可执行、可检查的结果。",
            "candidate_target_explanation": f"我已收到：{user_text}。已经达到澄清轮次上限，我会给出候选目标并推荐一个可先执行的方向。",
            "baseline_reply": f"我已收到：{user_text}。下一步可以用几个小问题确认当前基础，再决定起点。",
            "learning_step_reply": f"我已收到：{user_text}。我会给出一个小步学习任务，并保持可验证。",
            "checkpoint_reply": f"我已收到：{user_text}。我们可以用一个轻量检查点确认理解程度。",
            "review_reply": f"我已收到：{user_text}。我会优先安排复习和薄弱点回看。",
            "target_revision_reply": f"我已收到：{user_text}。我们可以先比较新旧目标，再决定是否调整路径。",
            "general_support_reply": f"我已收到：{user_text}。我会先帮你澄清意图，再给出下一步。",
            "fallback_reply": "当前模型路径不可用，但这条消息已经保存。我们可以先继续用保守回复推进。",
        }
    else:
        replies = {
            "target_clarification_reply": f"I received: {user_text}. Let's shape the learning goal into an executable, checkable outcome first.",
            "candidate_target_explanation": f"I received: {user_text}. We reached the clarification limit, so I'll show candidate targets and recommend one practical direction.",
            "baseline_reply": f"I received: {user_text}. Next, we can use a few small questions to confirm your current baseline.",
            "learning_step_reply": f"I received: {user_text}. I'll suggest one small learning step that stays easy to verify.",
            "checkpoint_reply": f"I received: {user_text}. We can use a lightweight checkpoint to check understanding.",
            "review_reply": f"I received: {user_text}. I'll prioritize review and weak spots before moving ahead.",
            "target_revision_reply": f"I received: {user_text}. Let's compare the old and new goals before changing the path.",
            "general_support_reply": f"I received: {user_text}. I'll clarify the intent first, then suggest the next step.",
            "fallback_reply": "The model path is unavailable, but your message was saved. We can continue with a conservative reply.",
        }
    return replies.get(prompt_job_type, replies["general_support_reply"])


def _candidate_target_text(*, lang: str, user_text: str, context: Mapping[str, object]) -> str:
    candidate_targets = context.get("candidate_targets")
    candidates = candidate_targets if isinstance(candidate_targets, tuple) else ()
    labels = tuple(
        str(candidate.get("label"))
        for candidate in candidates
        if isinstance(candidate, Mapping) and candidate.get("label")
    )
    recommended = context.get("recommended_target")
    recommended_label = str(recommended) if isinstance(recommended, str) and recommended else (labels[0] if labels else None)
    if lang == "zh":
        if not labels:
            return f"我已收到：{user_text}。已经达到澄清轮次上限，我会给出候选目标并推荐一个可先执行的方向。"
        candidate_lines = "\n".join(f"- {label}" for label in labels)
        return (
            f"我已收到：{user_text}。已经达到澄清轮次上限。候选目标：\n"
            f"{candidate_lines}\n"
            f"推荐：{recommended_label}"
        )
    if not labels:
        return f"I received: {user_text}. We reached the clarification limit, so I'll show candidate targets and recommend one practical direction."
    candidate_lines = "\n".join(f"- {label}" for label in labels)
    return (
        f"I received: {user_text}. We reached the clarification limit. Candidate targets:\n"
        f"{candidate_lines}\n"
        f"Recommended: {recommended_label}"
    )


def _intent_for_prompt_job_type(prompt_job_type: str) -> str:
    return {
        "target_clarification_reply": "target_clarification",
        "candidate_target_explanation": "target_clarification",
        "baseline_reply": "baseline",
        "learning_step_reply": "learning",
        "checkpoint_reply": "checkpoint",
        "review_reply": "review",
        "target_revision_reply": "target_revision",
        "general_support_reply": "general_support",
        "fallback_reply": "general_support",
    }.get(prompt_job_type, "general_support")

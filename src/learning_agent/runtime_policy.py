from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Literal


RiskLevel = Literal["low", "medium", "high"]
TokenBudgetPriority = Literal["token_saving", "quality_first"]


@dataclass(frozen=True)
class TokenBudgetProfile:
    step_name: str
    max_tokens: int
    priority: TokenBudgetPriority
    backend_call_mode: str
    ui_behavior: str
    fallback_strategy: str


@dataclass(frozen=True)
class TokenBudgetPolicy:
    source_intake_max_tokens: int = 0
    extraction_max_tokens: int = 2048
    summarization_max_tokens: int = 1024
    draft_assembly_max_tokens: int = 1536
    review_probe_max_tokens: int = 256
    evaluation_max_tokens: int = 768
    token_saving_priority_steps: tuple[str, ...] = ("source intake", "review probe", "evaluation")
    quality_first_priority_steps: tuple[str, ...] = ("extraction", "summarization", "draft assembly")

    def max_tokens_for_step(self, step_name: str) -> int:
        return self.profile_for_step(step_name).max_tokens

    def priority_for_step(self, step_name: str) -> TokenBudgetPriority:
        normalized_step = self._normalize_step_name(step_name)
        return self._priority_for_normalized_step(normalized_step)

    def backend_call_mode_for_step(self, step_name: str) -> str:
        return self.profile_for_step(step_name).backend_call_mode

    def ui_behavior_for_step(self, step_name: str) -> str:
        return self.profile_for_step(step_name).ui_behavior

    def fallback_strategy_for_step(self, step_name: str) -> str:
        return self.profile_for_step(step_name).fallback_strategy

    def profile_for_step(self, step_name: str) -> TokenBudgetProfile:
        normalized_step = self._normalize_step_name(step_name)
        priority = self._priority_for_normalized_step(normalized_step)
        profiles = {
            "source intake": TokenBudgetProfile(
                step_name=normalized_step,
                max_tokens=self.source_intake_max_tokens,
                priority=priority,
                backend_call_mode="metadata-only intake",
                ui_behavior="show routing-only intake state",
                fallback_strategy="route without generation and defer any analysis to extraction",
            ),
            "extraction": TokenBudgetProfile(
                step_name=normalized_step,
                max_tokens=self.extraction_max_tokens,
                priority=priority,
                backend_call_mode="chunked extraction",
                ui_behavior="surface partial extraction status",
                fallback_strategy="extract chunk by chunk and mark the result partial",
            ),
            "summarization": TokenBudgetProfile(
                step_name=normalized_step,
                max_tokens=self.summarization_max_tokens,
                priority=priority,
                backend_call_mode="compressed summary",
                ui_behavior="show compressed-summary status",
                fallback_strategy="collapse to bullet points and preserve citations",
            ),
            "draft assembly": TokenBudgetProfile(
                step_name=normalized_step,
                max_tokens=self.draft_assembly_max_tokens,
                priority=priority,
                backend_call_mode="skeleton assembly",
                ui_behavior="surface draft-skeleton status",
                fallback_strategy="emit knowledge-point skeletons and defer canonical rewriting",
            ),
            "review probe": TokenBudgetProfile(
                step_name=normalized_step,
                max_tokens=self.review_probe_max_tokens,
                priority=priority,
                backend_call_mode="single probe",
                ui_behavior="keep the probe lightweight and immediate",
                fallback_strategy="ask one short question with immediate feedback and no full retest",
            ),
            "evaluation": TokenBudgetProfile(
                step_name=normalized_step,
                max_tokens=self.evaluation_max_tokens,
                priority=priority,
                backend_call_mode="sampled evaluation",
                ui_behavior="label sampled evaluation and avoid exhaustive checks",
                fallback_strategy="sample traces and skip exhaustive benchmark expansion",
            ),
        }
        try:
            return profiles[normalized_step]
        except KeyError as error:
            raise KeyError(f"unknown token budget step: {step_name}") from error

    def summary(self) -> Mapping[str, int]:
        return {
            "source_intake_max_tokens": self.source_intake_max_tokens,
            "extraction_max_tokens": self.extraction_max_tokens,
            "summarization_max_tokens": self.summarization_max_tokens,
            "draft_assembly_max_tokens": self.draft_assembly_max_tokens,
            "review_probe_max_tokens": self.review_probe_max_tokens,
            "evaluation_max_tokens": self.evaluation_max_tokens,
        }

    @staticmethod
    def _normalize_step_name(step_name: str) -> str:
        normalized_step = step_name.strip().lower()
        aliases = {
            "source_intake": "source intake",
            "source-intake": "source intake",
            "draft-assembly": "draft assembly",
            "draft_assembly": "draft assembly",
            "review_probe": "review probe",
            "review-probe": "review probe",
        }
        return aliases.get(normalized_step, normalized_step)

    def _priority_for_normalized_step(self, normalized_step: str) -> TokenBudgetPriority:
        if normalized_step in self.token_saving_priority_steps:
            return "token_saving"
        if normalized_step in self.quality_first_priority_steps:
            return "quality_first"
        raise KeyError(f"unknown token budget step: {normalized_step}")


@dataclass(frozen=True)
class TargetClarificationPolicy:
    max_rounds: int = 5
    fallback_candidate_count: int = 3
    fallback_candidate_confidences: tuple[float, float, float] = (0.66, 0.55, 0.44)


@dataclass(frozen=True)
class BaselinePlacementPolicy:
    fragile_prerequisite_threshold: int = 1
    bridge_prerequisite_threshold: int = 2
    strong_prerequisite_threshold: int = 3
    application_readiness_threshold: int = 2
    strong_application_threshold: int = 3
    low_misconception_threshold: int = 1
    targeted_misconception_threshold: int = 2
    light_scaffolding_self_regulation_threshold: int = 2
    missing_tool_familiarity_score: int = 0


@dataclass(frozen=True)
class ConflictPolicy:
    confidence_threshold: float = 0.70
    escalation_threshold: float = 0.60
    high_risk_forces_escalation: bool = True
    recommendation_fallback: str = "recommendation with user override"


@dataclass(frozen=True)
class ReviewPolicy:
    cadence_days_by_stage: tuple[int, ...] = field(
        default_factory=lambda: tuple(default.cadence_days for _, default in REVIEW_STAGE_DEFAULTS)
    )
    max_prompts: int = 1
    feedback_mode: str = "immediate"
    full_retest: bool = False


@dataclass(frozen=True)
class ReviewStagePolicy:
    cadence_days: int
    cadence_label: str


REVIEW_STAGE_DEFAULTS: tuple[tuple[str, ReviewStagePolicy], ...] = (
    (
        "Foundation",
        ReviewStagePolicy(
            cadence_days=1,
            cadence_label="high-frequency review with immediate reinforcement",
        ),
    ),
    (
        "Core",
        ReviewStagePolicy(
            cadence_days=3,
            cadence_label="standard spaced review",
        ),
    ),
    (
        "Application",
        ReviewStagePolicy(
            cadence_days=2,
            cadence_label="adaptive review after transfer attempts",
        ),
    ),
    (
        "Reinforcement",
        ReviewStagePolicy(
            cadence_days=7,
            cadence_label="spaced reinforcement with targeted probes",
        ),
    ),
    (
        "Review",
        ReviewStagePolicy(
            cadence_days=14,
            cadence_label="maintenance review with lightweight probes",
        ),
    ),
)


@dataclass(frozen=True)
class MemoryTimingPolicy:
    short_term_ttl_hours: int = 24
    clarification_candidate_ttl_hours: int = 48
    draft_soft_decay_days: int = 7
    long_term_soft_decay_days: int = 90
    long_term_expiration_days: int | None = None
    validation_count_for_promotion: int = 2


@dataclass(frozen=True)
class CheckpointPolicy:
    coverage_threshold: float = 0.80
    understanding_threshold: float = 0.75
    application_threshold: float = 0.70
    remediation_retry_limit: int = 1
    rollback_order: str = "remediate-then-rollback"


@dataclass(frozen=True)
class CheckpointAssessment:
    coverage: float
    understanding: float
    application: float


@dataclass(frozen=True)
class ConflictEscalationDecision:
    escalate: bool
    fallback_action: str
    reason: str


@dataclass(frozen=True)
class LearningRuntimePolicy:
    clarification: TargetClarificationPolicy = field(default_factory=TargetClarificationPolicy)
    baseline: BaselinePlacementPolicy = field(default_factory=BaselinePlacementPolicy)
    conflict: ConflictPolicy = field(default_factory=ConflictPolicy)
    token_budget: TokenBudgetPolicy = field(default_factory=TokenBudgetPolicy)
    review: ReviewPolicy = field(
        default_factory=lambda: ReviewPolicy(
            cadence_days_by_stage=tuple(default.cadence_days for _, default in REVIEW_STAGE_DEFAULTS)
        )
    )
    memory: MemoryTimingPolicy = field(default_factory=MemoryTimingPolicy)
    checkpoint: CheckpointPolicy = field(default_factory=CheckpointPolicy)
    review_stage_policies: Mapping[str, ReviewStagePolicy] = field(
        default_factory=lambda: {stage_name: default for stage_name, default in REVIEW_STAGE_DEFAULTS}
    )

    def review_cadence_days_for_stage(self, stage_name: str) -> int:
        try:
            return self.review_stage_policies[stage_name].cadence_days
        except KeyError as error:
            raise KeyError(f"unknown curriculum stage for review cadence: {stage_name}") from error

    def review_cadence_label_for_stage(self, stage_name: str) -> str:
        try:
            return self.review_stage_policies[stage_name].cadence_label
        except KeyError as error:
            raise KeyError(f"unknown curriculum stage for review cadence: {stage_name}") from error

    def target_candidate_confidences(self) -> tuple[float, float, float]:
        return self.clarification.fallback_candidate_confidences

    def is_confident_enough(self, confidence: float) -> bool:
        return confidence >= self.conflict.confidence_threshold

    def should_escalate_conflict(
        self,
        confidence: float,
        *,
        risk_level: RiskLevel = "medium",
        conflict_count: int = 1,
    ) -> ConflictEscalationDecision:
        if risk_level == "high" and self.conflict.high_risk_forces_escalation:
            return ConflictEscalationDecision(
                escalate=True,
                fallback_action="ask the user to decide",
                reason="high-risk conflicts always escalate to the user",
            )

        if conflict_count > 1:
            return ConflictEscalationDecision(
                escalate=True,
                fallback_action="ask the user to decide",
                reason="repeated conflicts escalate instead of being resolved silently",
            )

        if confidence < self.conflict.escalation_threshold:
            return ConflictEscalationDecision(
                escalate=True,
                fallback_action="ask the user to decide",
                reason="confidence dropped below the conflict escalation threshold",
            )

        return ConflictEscalationDecision(
            escalate=False,
            fallback_action=self.conflict.recommendation_fallback,
            reason="confidence stayed high enough for recommendation-first handling",
        )

    def checkpoint_passes(self, assessment: CheckpointAssessment) -> bool:
        return (
            assessment.coverage >= self.checkpoint.coverage_threshold
            and assessment.understanding >= self.checkpoint.understanding_threshold
            and assessment.application >= self.checkpoint.application_threshold
        )

    def memory_policy_summary(self) -> Mapping[str, int | None]:
        return {
            "short_term_ttl_hours": self.memory.short_term_ttl_hours,
            "clarification_candidate_ttl_hours": self.memory.clarification_candidate_ttl_hours,
            "draft_soft_decay_days": self.memory.draft_soft_decay_days,
            "long_term_soft_decay_days": self.memory.long_term_soft_decay_days,
            "long_term_expiration_days": self.memory.long_term_expiration_days,
            "validation_count_for_promotion": self.memory.validation_count_for_promotion,
        }

    def token_budget_summary(self) -> Mapping[str, int]:
        return self.token_budget.summary()

    def token_budget_priority_summary(self) -> Mapping[str, tuple[str, ...]]:
        return {
            "token_saving_priority_steps": self.token_budget.token_saving_priority_steps,
            "quality_first_priority_steps": self.token_budget.quality_first_priority_steps,
        }

    def short_term_memory_is_expired(self, age_hours: int) -> bool:
        return age_hours >= self.memory.short_term_ttl_hours

    def clarification_candidate_is_expired(self, age_hours: int) -> bool:
        return age_hours >= self.memory.clarification_candidate_ttl_hours

    def draft_memory_should_soft_decay(self, age_days: int) -> bool:
        return age_days >= self.memory.draft_soft_decay_days

    def long_term_memory_should_soft_decay(self, age_days: int) -> bool:
        return age_days >= self.memory.long_term_soft_decay_days


LEARNING_RUNTIME_POLICY = LearningRuntimePolicy()

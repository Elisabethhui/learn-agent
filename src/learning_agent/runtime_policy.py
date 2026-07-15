from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Literal


RiskLevel = Literal["low", "medium", "high"]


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

    def short_term_memory_is_expired(self, age_hours: int) -> bool:
        return age_hours >= self.memory.short_term_ttl_hours

    def clarification_candidate_is_expired(self, age_hours: int) -> bool:
        return age_hours >= self.memory.clarification_candidate_ttl_hours

    def draft_memory_should_soft_decay(self, age_days: int) -> bool:
        return age_days >= self.memory.draft_soft_decay_days

    def long_term_memory_should_soft_decay(self, age_days: int) -> bool:
        return age_days >= self.memory.long_term_soft_decay_days


LEARNING_RUNTIME_POLICY = LearningRuntimePolicy()

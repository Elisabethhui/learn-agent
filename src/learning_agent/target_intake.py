from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Sequence


ClarificationStatus = Literal["stable", "clarifying", "candidate_fallback"]


@dataclass(frozen=True)
class ClarificationRound:
    round_number: int
    question: str
    answer: str
    is_clear: bool


@dataclass(frozen=True)
class TargetCandidate:
    label: str
    rationale: str
    confidence: float


@dataclass(frozen=True)
class TargetClarificationResult:
    status: ClarificationStatus
    rounds_used: int
    stable_target: str | None = None
    candidates: tuple[TargetCandidate, ...] = ()
    recommended_target: TargetCandidate | None = None
    recommendation_reason: str | None = None


class TargetClarifier:
    max_rounds = 5

    def resolve(self, vague_target: str, rounds: Sequence[ClarificationRound]) -> TargetClarificationResult:
        bounded_rounds = tuple(rounds[: self.max_rounds])
        stable_round = self._first_clear_round(bounded_rounds)
        if stable_round is not None:
            return TargetClarificationResult(
                status="stable",
                rounds_used=stable_round.round_number,
                stable_target=stable_round.answer.strip(),
            )

        if len(rounds) < self.max_rounds:
            return TargetClarificationResult(
                status="clarifying",
                rounds_used=len(rounds),
            )

        candidates = self.generate_candidates(vague_target)
        recommended_target = self.recommend(candidates, vague_target)
        return TargetClarificationResult(
            status="candidate_fallback",
            rounds_used=min(len(rounds), self.max_rounds),
            candidates=candidates,
            recommended_target=recommended_target,
            recommendation_reason=self._recommendation_reason(vague_target, recommended_target),
        )

    def generate_candidates(self, vague_target: str) -> tuple[TargetCandidate, ...]:
        subject = self._normalize_subject(vague_target)
        return (
            TargetCandidate(
                label=f"Build practical skills in {subject}",
                rationale="Best when the user wants the most executable learning path first.",
                confidence=0.66,
            ),
            TargetCandidate(
                label=f"Learn the concepts behind {subject}",
                rationale="Best when the user wants foundations and theory before practice.",
                confidence=0.55,
            ),
            TargetCandidate(
                label=f"Evaluate and compare {subject}",
                rationale="Best when the user mainly wants judgment and selection skill.",
                confidence=0.44,
            ),
        )

    def recommend(self, candidates: Sequence[TargetCandidate], vague_target: str) -> TargetCandidate:
        if not candidates:
            raise ValueError("at least one candidate is required")

        normalized = vague_target.lower()
        if self._matches_any(normalized, ("build", "ship", "make", "app", "project", "apply", "practice", "tool", "workflow")):
            return candidates[0]
        if self._matches_any(normalized, ("theory", "concept", "fundamental", "understand", "why")):
            return candidates[1 if len(candidates) > 1 else 0]
        if self._matches_any(normalized, ("evaluate", "compare", "choose", "judge", "assess")):
            return candidates[2 if len(candidates) > 2 else -1]
        return candidates[0]

    def _recommendation_reason(self, vague_target: str, candidate: TargetCandidate) -> str:
        normalized = vague_target.lower()
        if self._matches_any(
            normalized, ("build", "ship", "make", "app", "project", "apply", "practice", "tool", "workflow")
        ):
            return f"Recommended because {candidate.label} best matches the stated intent and is the most practical executable path."
        if self._matches_any(normalized, ("theory", "concept", "fundamental", "understand", "why")):
            return f"Recommended because {candidate.label} reads as a concepts-first learning goal."
        if self._matches_any(normalized, ("evaluate", "compare", "choose", "judge", "assess")):
            return f"Recommended because {candidate.label} reads as a comparison or evaluation goal."
        return f"Recommended because {candidate.label} is the most practical interpretation of the vague target."

    def _first_clear_round(self, rounds: Sequence[ClarificationRound]) -> ClarificationRound | None:
        for round_result in rounds:
            if round_result.is_clear and round_result.answer.strip():
                return round_result
        return None

    def _normalize_subject(self, vague_target: str) -> str:
        text = vague_target.strip().rstrip("?.!")
        lower = text.lower()
        prefixes = (
            "learn ",
            "study ",
            "master ",
            "understand ",
            "improve at ",
            "get better at ",
            "figure out ",
        )
        for prefix in prefixes:
            if lower.startswith(prefix):
                return text[len(prefix) :].strip() or "the topic"
        return text or "the topic"

    @staticmethod
    def _matches_any(text: str, keywords: tuple[str, ...]) -> bool:
        return any(keyword in text for keyword in keywords)


@dataclass(frozen=True)
class PrerequisiteSignal:
    prerequisite_id: str
    score: int
    required: bool = True
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class BaselineDimensionSignal:
    score: int
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class CurriculumPlacement:
    start_stage: str
    pace: str
    review_focus: str
    scaffolding: str
    rationale: str


@dataclass(frozen=True)
class BaselineVector:
    baseline_id: str
    target_id: str
    prerequisites: tuple[PrerequisiteSignal, ...]
    misconception_profile: BaselineDimensionSignal
    application_readiness: BaselineDimensionSignal
    fluency: BaselineDimensionSignal
    self_regulation: BaselineDimensionSignal
    representation_tool_familiarity: BaselineDimensionSignal | None
    curriculum_placement: CurriculumPlacement = field(compare=False)

    def weakest_required_prerequisite_score(self) -> int:
        required_scores = [prerequisite.score for prerequisite in self.prerequisites if prerequisite.required]
        if not required_scores:
            raise ValueError("at least one required prerequisite is needed")
        return min(required_scores)

    def dimension_scores(self) -> dict[str, object]:
        scores: dict[str, object] = {
            "prerequisites": {
                prerequisite.prerequisite_id: prerequisite.score for prerequisite in self.prerequisites
            },
            "misconception_profile": self.misconception_profile.score,
            "application_readiness": self.application_readiness.score,
            "fluency": self.fluency.score,
            "self_regulation": self.self_regulation.score,
        }
        if self.representation_tool_familiarity is not None:
            scores["representation_tool_familiarity"] = self.representation_tool_familiarity.score
        return scores


def build_baseline_vector(
    *,
    baseline_id: str,
    target_id: str,
    prerequisites: Sequence[PrerequisiteSignal],
    misconception_profile: BaselineDimensionSignal,
    application_readiness: BaselineDimensionSignal,
    fluency: BaselineDimensionSignal,
    self_regulation: BaselineDimensionSignal,
    representation_tool_familiarity: BaselineDimensionSignal | None = None,
) -> BaselineVector:
    prerequisite_tuple = tuple(prerequisites)
    placement = _derive_curriculum_placement(
        prerequisites=prerequisite_tuple,
        misconception_profile=misconception_profile,
        application_readiness=application_readiness,
        fluency=fluency,
        self_regulation=self_regulation,
        representation_tool_familiarity=representation_tool_familiarity,
    )
    return BaselineVector(
        baseline_id=baseline_id,
        target_id=target_id,
        prerequisites=prerequisite_tuple,
        misconception_profile=misconception_profile,
        application_readiness=application_readiness,
        fluency=fluency,
        self_regulation=self_regulation,
        representation_tool_familiarity=representation_tool_familiarity,
        curriculum_placement=placement,
    )


def _derive_curriculum_placement(
    *,
    prerequisites: Sequence[PrerequisiteSignal],
    misconception_profile: BaselineDimensionSignal,
    application_readiness: BaselineDimensionSignal,
    fluency: BaselineDimensionSignal,
    self_regulation: BaselineDimensionSignal,
    representation_tool_familiarity: BaselineDimensionSignal | None,
) -> CurriculumPlacement:
    required_scores = [prerequisite.score for prerequisite in prerequisites if prerequisite.required]
    weakest_required_prerequisite = min(required_scores) if required_scores else 0

    if representation_tool_familiarity is not None and representation_tool_familiarity.score == 0:
        return CurriculumPlacement(
            start_stage="foundation",
            pace="slow",
            review_focus="format onboarding",
            scaffolding="explicit format support",
            rationale="Representation or tool familiarity is missing, so the learner needs a format-onboarding step first.",
        )

    if weakest_required_prerequisite <= 1:
        return CurriculumPlacement(
            start_stage="foundation",
            pace="slow" if fluency.score <= 1 else "moderate",
            review_focus="prerequisite remediation",
            scaffolding="explicit guidance",
            rationale="The weakest required prerequisite is still fragile, so the plan should start with foundation work.",
        )

    if weakest_required_prerequisite == 2:
        if application_readiness.score <= 1 or misconception_profile.score >= 2:
            return CurriculumPlacement(
                start_stage="foundation-core boundary",
                pace="moderate" if fluency.score >= 2 else "slow",
                review_focus="targeted remediation",
                scaffolding="moderate scaffolding",
                rationale=(
                    "Required prerequisites are partially ready, but application readiness or misconception risk still "
                    "calls for a foundation-to-core bridge."
                ),
            )
        return CurriculumPlacement(
            start_stage="core",
            pace="moderate",
            review_focus="standard spaced review" if misconception_profile.score <= 1 else "targeted remediation",
            scaffolding="normal scaffolding" if self_regulation.score >= 2 else "moderate scaffolding",
            rationale="Required prerequisites are mostly workable, so the plan can start in core with targeted support.",
        )

    if application_readiness.score >= 2 and fluency.score >= 2:
        if application_readiness.score >= 3 and fluency.score >= 3 and misconception_profile.score <= 1:
            return CurriculumPlacement(
                start_stage="application",
                pace="fast",
                review_focus="standard spaced review",
                scaffolding="lighter scaffolding" if self_regulation.score >= 2 else "moderate scaffolding",
                rationale="The learner is ready for transfer-heavy work, so the plan can begin at the application stage.",
            )
        return CurriculumPlacement(
            start_stage="core",
            pace="moderate" if fluency.score == 2 else "fast",
            review_focus="standard spaced review",
            scaffolding="lighter scaffolding" if self_regulation.score >= 2 else "moderate scaffolding",
            rationale="Required prerequisites are strong enough to begin in core without over-revisiting basics.",
        )

    return CurriculumPlacement(
        start_stage="core",
        pace="moderate",
        review_focus="targeted remediation",
        scaffolding="moderate scaffolding",
        rationale="The learner is beyond foundation, but application readiness still needs structured support.",
    )

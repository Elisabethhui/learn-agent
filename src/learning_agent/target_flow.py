from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

from .target_intake import (
    BaselineDimensionSignal,
    BaselineVector,
    ClarificationRound,
    PrerequisiteSignal,
    TargetCandidate,
    TargetClarifier,
    TargetClarificationResult,
    build_baseline_vector,
)

TargetConvergenceState = Literal["clarifying", "converged"]


@dataclass(frozen=True)
class TargetFlowRequest:
    vague_target: str
    clarification_rounds: tuple[ClarificationRound, ...]
    baseline_id: str
    target_id: str
    prerequisites: tuple[PrerequisiteSignal, ...]
    misconception_profile: BaselineDimensionSignal
    application_readiness: BaselineDimensionSignal
    fluency: BaselineDimensionSignal
    self_regulation: BaselineDimensionSignal
    representation_tool_familiarity: BaselineDimensionSignal | None = None


@dataclass(frozen=True)
class TargetFlowSnapshot:
    request: TargetFlowRequest
    clarification_result: TargetClarificationResult
    resolved_target: str
    target_convergence_state: TargetConvergenceState
    target_converged: bool
    convergence_reason: str
    baseline_vector: BaselineVector

    @property
    def candidate_targets(self) -> tuple[TargetCandidate, ...]:
        return self.clarification_result.candidates

    @property
    def recommended_target(self) -> TargetCandidate | None:
        return self.clarification_result.recommended_target


class TargetFlowBackend(ABC):
    @abstractmethod
    def build_snapshot(self, request: TargetFlowRequest) -> TargetFlowSnapshot:
        raise NotImplementedError


class MockTargetFlowBackend(TargetFlowBackend):
    def build_snapshot(self, request: TargetFlowRequest) -> TargetFlowSnapshot:
        clarifier = TargetClarifier()
        clarification_result = clarifier.resolve(request.vague_target, request.clarification_rounds)

        if clarification_result.status == "stable" and clarification_result.stable_target is not None:
            resolved_target = clarification_result.stable_target
            convergence_state: TargetConvergenceState = "converged"
            convergence_reason = "the clarification dialogue resolved to a stable target"
        elif clarification_result.recommended_target is not None:
            resolved_target = clarification_result.recommended_target.label
            convergence_state = "converged"
            convergence_reason = clarification_result.recommendation_reason or (
                "the clarification dialogue reached the five-round cap and selected a recommendation"
            )
        else:
            resolved_target = request.vague_target.strip() or "the topic"
            convergence_state = "clarifying"
            convergence_reason = "the target is still being clarified"

        baseline_vector = build_baseline_vector(
            baseline_id=request.baseline_id,
            target_id=request.target_id,
            prerequisites=request.prerequisites,
            misconception_profile=request.misconception_profile,
            application_readiness=request.application_readiness,
            fluency=request.fluency,
            self_regulation=request.self_regulation,
            representation_tool_familiarity=request.representation_tool_familiarity,
        )
        return TargetFlowSnapshot(
            request=request,
            clarification_result=clarification_result,
            resolved_target=resolved_target,
            target_convergence_state=convergence_state,
            target_converged=convergence_state == "converged",
            convergence_reason=convergence_reason,
            baseline_vector=baseline_vector,
        )


def build_target_flow_backend() -> TargetFlowBackend:
    return MockTargetFlowBackend()


def build_demo_target_flow_request() -> TargetFlowRequest:
    rounds = tuple(
        ClarificationRound(
            round_number=round_number,
            question=question,
            answer="still broad",
            is_clear=False,
        )
        for round_number, question in (
            (1, "What do you want to be able to do?"),
            (2, "Where will you use this learning?"),
            (3, "Do you want practice, theory, or evaluation first?"),
            (4, "What would success look like in one sentence?"),
            (5, "What should I optimize for first?"),
        )
    )
    return TargetFlowRequest(
        vague_target="learn ai",
        clarification_rounds=rounds,
        baseline_id="baseline-clarified-001",
        target_id="target-clarified-001",
        prerequisites=(
            PrerequisiteSignal(prerequisite_id="prereq-logic", score=2, required=True, evidence=("can follow guided examples",)),
            PrerequisiteSignal(prerequisite_id="prereq-python", score=3, required=True, evidence=("can write simple scripts",)),
        ),
        misconception_profile=BaselineDimensionSignal(score=1, evidence=("few systematic misconceptions",)),
        application_readiness=BaselineDimensionSignal(score=2, evidence=("can attempt transfer with help",)),
        fluency=BaselineDimensionSignal(score=2, evidence=("works slowly but accurately",)),
        self_regulation=BaselineDimensionSignal(score=2, evidence=("can keep going with prompts",)),
    )


def build_demo_target_flow_snapshot() -> TargetFlowSnapshot:
    backend = build_target_flow_backend()
    return backend.build_snapshot(build_demo_target_flow_request())

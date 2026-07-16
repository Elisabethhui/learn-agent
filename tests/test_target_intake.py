from __future__ import annotations

import unittest

from learning_agent.target_intake import (
    BaselineDimensionSignal,
    BaselineVector,
    ClarificationRound,
    PrerequisiteSignal,
    TargetClarifier,
    build_baseline_vector,
)
from learning_agent.target_flow import build_demo_target_flow_snapshot
from learning_agent.runtime_policy import LEARNING_RUNTIME_POLICY


class TargetIntakeTest(unittest.TestCase):
    def test_target_clarification_falls_back_after_five_ambiguous_rounds(self) -> None:
        clarifier = TargetClarifier()
        rounds = [
            ClarificationRound(
                round_number=round_number,
                question=f"Round {round_number} question",
                answer="still vague",
                is_clear=False,
            )
            for round_number in range(1, 6)
        ]

        result = clarifier.resolve("learn ai", rounds)

        self.assertEqual(result.status, "candidate_fallback")
        self.assertEqual(result.rounds_used, 5)
        self.assertIsNone(result.stable_target)
        self.assertEqual(len(result.candidates), LEARNING_RUNTIME_POLICY.clarification.fallback_candidate_count)
        self.assertIn(result.recommended_target, result.candidates)
        self.assertIn("practical", result.recommendation_reason)
        self.assertEqual(
            tuple(candidate.confidence for candidate in result.candidates),
            LEARNING_RUNTIME_POLICY.target_candidate_confidences(),
        )

    def test_target_clarification_returns_stable_target_when_a_round_resolves_it(self) -> None:
        clarifier = TargetClarifier()
        rounds = [
            ClarificationRound(
                round_number=1,
                question="What do you want to learn?",
                answer="still vague",
                is_clear=False,
            ),
            ClarificationRound(
                round_number=2,
                question="What is the concrete outcome?",
                answer="Build a small AI app",
                is_clear=True,
            ),
        ]

        result = clarifier.resolve("learn ai", rounds)

        self.assertEqual(result.status, "stable")
        self.assertEqual(result.rounds_used, 2)
        self.assertEqual(result.stable_target, "Build a small AI app")
        self.assertEqual(result.candidates, ())
        self.assertIsNone(result.recommended_target)

    def test_target_clarification_keeps_asking_before_the_five_round_limit(self) -> None:
        clarifier = TargetClarifier()
        rounds = [
            ClarificationRound(
                round_number=1,
                question="What do you want to learn?",
                answer="still vague",
                is_clear=False,
            ),
            ClarificationRound(
                round_number=2,
                question="What would success look like?",
                answer="still vague",
                is_clear=False,
            ),
        ]

        result = clarifier.resolve("learn ai", rounds)

        self.assertEqual(result.status, "clarifying")
        self.assertEqual(result.rounds_used, 2)
        self.assertIsNone(result.stable_target)
        self.assertEqual(result.candidates, ())
        self.assertIsNone(result.recommended_target)

    def test_baseline_vector_is_a_diagnostic_profile_not_a_single_score(self) -> None:
        vector = build_baseline_vector(
            baseline_id="baseline-01",
            target_id="target-01",
            prerequisites=(
                PrerequisiteSignal(
                    prerequisite_id="prereq-1",
                    score=1,
                    required=True,
                    evidence=("needs reminders",),
                ),
                PrerequisiteSignal(
                    prerequisite_id="prereq-2",
                    score=3,
                    required=True,
                    evidence=("solves direct items",),
                ),
            ),
            misconception_profile=BaselineDimensionSignal(
                score=2,
                evidence=("repeats one wrong rule",),
            ),
            application_readiness=BaselineDimensionSignal(
                score=1,
                evidence=("can only repeat examples",),
            ),
            fluency=BaselineDimensionSignal(
                score=2,
                evidence=("slow but accurate",),
            ),
            self_regulation=BaselineDimensionSignal(
                score=1,
                evidence=("needs explicit prompts",),
            ),
        )

        self.assertIsInstance(vector, BaselineVector)
        self.assertFalse(hasattr(vector, "overall_score"))
        self.assertEqual(vector.baseline_id, "baseline-01")
        self.assertEqual(vector.weakest_required_prerequisite_score(), 1)
        self.assertEqual(vector.curriculum_placement.start_stage, "foundation")
        self.assertIn("weakest required prerequisite", vector.curriculum_placement.rationale)
        self.assertEqual(
            vector.dimension_scores(),
            {
                "prerequisites": {"prereq-1": 1, "prereq-2": 3},
                "misconception_profile": 2,
                "application_readiness": 1,
                "fluency": 2,
                "self_regulation": 1,
            },
        )

    def test_baseline_vector_advances_when_required_prerequisites_are_strong(self) -> None:
        vector = build_baseline_vector(
            baseline_id="baseline-02",
            target_id="target-02",
            prerequisites=(
                PrerequisiteSignal(
                    prerequisite_id="prereq-1",
                    score=3,
                    required=True,
                    evidence=("ready",),
                ),
                PrerequisiteSignal(
                    prerequisite_id="prereq-2",
                    score=2,
                    required=True,
                    evidence=("mostly ready",),
                ),
            ),
            misconception_profile=BaselineDimensionSignal(score=1, evidence=("few errors",)),
            application_readiness=BaselineDimensionSignal(score=2, evidence=("transfer attempts work",)),
            fluency=BaselineDimensionSignal(score=3, evidence=("fast and accurate",)),
            self_regulation=BaselineDimensionSignal(score=2, evidence=("good planning",)),
            representation_tool_familiarity=BaselineDimensionSignal(score=2, evidence=("comfortable with format",)),
        )

        self.assertEqual(vector.curriculum_placement.start_stage, "core")
        self.assertEqual(vector.curriculum_placement.pace, "moderate")
        self.assertEqual(vector.curriculum_placement.review_focus, "standard spaced review")
        self.assertEqual(vector.representation_tool_familiarity.score, 2)

    def test_target_flow_snapshot_connects_recommendation_to_a_diagnostic_baseline(self) -> None:
        snapshot = build_demo_target_flow_snapshot()

        self.assertEqual(snapshot.clarification_result.status, "candidate_fallback")
        self.assertTrue(snapshot.target_converged)
        self.assertEqual(snapshot.target_convergence_state, "converged")
        self.assertEqual(len(snapshot.candidate_targets), LEARNING_RUNTIME_POLICY.clarification.fallback_candidate_count)
        self.assertIsNotNone(snapshot.recommended_target)
        self.assertEqual(snapshot.resolved_target, snapshot.recommended_target.label)
        self.assertEqual(snapshot.baseline_vector.baseline_id, "baseline-clarified-001")
        self.assertEqual(snapshot.baseline_vector.curriculum_placement.start_stage, "core")
        self.assertIn("prerequisites", snapshot.baseline_vector.dimension_scores())
        self.assertFalse(hasattr(snapshot.baseline_vector, "overall_score"))


if __name__ == "__main__":
    unittest.main()

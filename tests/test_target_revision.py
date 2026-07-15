from __future__ import annotations

import unittest

from learning_agent.curriculum import TargetRevisionHandler, TargetRevisionMode
from learning_agent.target_intake import (
    BaselineDimensionSignal,
    ClarificationRound,
    PrerequisiteSignal,
    build_baseline_vector,
)


class TargetRevisionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.baseline = build_baseline_vector(
            baseline_id="baseline-01",
            target_id="target-01",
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
        )
        self.handler = TargetRevisionHandler()
        self.current_version = self.handler.build_initial_version(
            curriculum_id="curriculum-01",
            target_id="target-01",
            baseline=self.baseline,
            source_material_available=True,
        )

    def test_revision_modes_are_distinct_and_preserve_version_history(self) -> None:
        mode_expectations: dict[TargetRevisionMode, str] = {
            "refine": "superseded",
            "branch": "branched",
            "replace": "superseded",
        }

        for mode, expected_previous_state in mode_expectations.items():
            with self.subTest(mode=mode):
                result = self.handler.revise(
                    self.current_version,
                    mode=mode,
                    proposed_target="learn backend systems",
                    clarification_rounds=(
                        ClarificationRound(
                            round_number=1,
                            question="What is the new direction?",
                            answer="Design backend systems",
                            is_clear=True,
                        ),
                    ),
                    source_material_available=True,
                )

                self.assertEqual(result.status, "committed")
                self.assertIsNotNone(result.new_version)
                self.assertEqual(result.mode, mode)
                self.assertEqual(result.preserved_versions, (self.current_version,))
                self.assertEqual(result.new_version.parent_version_id, self.current_version.version_id)
                self.assertEqual(result.new_version.revision_mode, mode)
                self.assertEqual(result.state_changes[0].version_id, self.current_version.version_id)
                self.assertEqual(result.state_changes[0].state, expected_previous_state)
                self.assertEqual(result.state_changes[1].state, "active")

    def test_revision_retains_old_review_items_with_lower_priority(self) -> None:
        result = self.handler.revise(
            self.current_version,
            mode="refine",
            proposed_target="learn backend systems",
            clarification_rounds=(
                ClarificationRound(
                    round_number=1,
                    question="What is the new direction?",
                    answer="Design backend systems",
                    is_clear=True,
                ),
            ),
            source_material_available=True,
        )

        retained_priorities = [item.priority for item in result.retained_review_items]
        active_priorities = [
            item.priority
            for item in result.new_version.review_items
            if item.retained_from_version_id is None
        ]

        self.assertTrue(retained_priorities)
        self.assertTrue(active_priorities)
        self.assertLess(max(retained_priorities), max(active_priorities))
        self.assertTrue(
            all(item.retained_from_version_id == self.current_version.version_id for item in result.retained_review_items)
        )

    def test_vague_revision_target_reenters_clarification_before_commit(self) -> None:
        result = self.handler.revise(
            self.current_version,
            mode="replace",
            proposed_target="learn backend systems",
            clarification_rounds=(
                ClarificationRound(
                    round_number=1,
                    question="What is the new direction?",
                    answer="still vague",
                    is_clear=False,
                ),
            ),
            source_material_available=True,
        )

        self.assertEqual(result.status, "clarifying")
        self.assertIsNone(result.new_version)
        self.assertEqual(result.preserved_versions, (self.current_version,))
        self.assertIsNotNone(result.clarification_result)
        self.assertEqual(result.clarification_result.status, "clarifying")
        self.assertIn("clarification", result.follow_up_action)


if __name__ == "__main__":
    unittest.main()

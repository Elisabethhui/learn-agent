from __future__ import annotations

import unittest

from learning_agent.curriculum import (
    CheckpointLoop,
    CurriculumLifecycleEvent,
    CurriculumLifecycleStateMachine,
    CurriculumOrchestrator,
)
from learning_agent.target_intake import (
    BaselineDimensionSignal,
    PrerequisiteSignal,
    build_baseline_vector,
)
from learning_agent.runtime_policy import CheckpointAssessment, LEARNING_RUNTIME_POLICY


class CurriculumOrchestrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.baseline = build_baseline_vector(
            baseline_id="baseline-01",
            target_id="target-01",
            prerequisites=(
                PrerequisiteSignal(
                    prerequisite_id="prereq-1",
                    score=2,
                    required=True,
                    evidence=("knows the basics",),
                ),
                PrerequisiteSignal(
                    prerequisite_id="prereq-2",
                    score=3,
                    required=True,
                    evidence=("can apply with prompts",),
                ),
            ),
            misconception_profile=BaselineDimensionSignal(score=1, evidence=("few systematic errors",)),
            application_readiness=BaselineDimensionSignal(score=2, evidence=("transfer is partial",)),
            fluency=BaselineDimensionSignal(score=2, evidence=("moderate speed",)),
            self_regulation=BaselineDimensionSignal(score=2, evidence=("can follow steps",)),
        )

    def test_five_stage_curriculum_is_ordered(self) -> None:
        orchestrator = CurriculumOrchestrator()

        stage_names = [stage.name for stage in orchestrator.stage_catalog()]

        self.assertEqual(
            stage_names,
            ["Foundation", "Core", "Application", "Reinforcement", "Review"],
        )
        self.assertEqual(
            [stage.order for stage in orchestrator.stage_catalog()],
            [1, 2, 3, 4, 5],
        )

    def test_build_plan_outputs_stage_checkpoint_review_adjustment_rules_and_fallback(self) -> None:
        orchestrator = CurriculumOrchestrator()

        plan = orchestrator.build_plan(
            target_id="target-01",
            baseline=self.baseline,
            source_material_available=False,
        )

        self.assertEqual([stage.stage_name for stage in plan.stage_plans], [
            "Foundation",
            "Core",
            "Application",
            "Reinforcement",
            "Review",
        ])
        self.assertEqual(len(plan.checkpoint_plans), 5)
        self.assertEqual(len(plan.review_plans), 5)
        self.assertTrue(plan.adjustment_rules)
        self.assertEqual(
            plan.no_source_fallback.order,
            ("local knowledge base", "curated materials", "internet search"),
        )
        self.assertEqual(plan.baseline_id, "baseline-01")

        first_checkpoint = plan.checkpoint_plans[0]
        self.assertEqual(
            first_checkpoint.pass_criteria,
            ("coverage", "understanding", "application"),
        )
        self.assertEqual(
            first_checkpoint.pass_thresholds,
            (
                LEARNING_RUNTIME_POLICY.checkpoint.coverage_threshold,
                LEARNING_RUNTIME_POLICY.checkpoint.understanding_threshold,
                LEARNING_RUNTIME_POLICY.checkpoint.application_threshold,
            ),
        )
        self.assertTrue(first_checkpoint.remediation_before_rollback)
        self.assertEqual(first_checkpoint.rollback_order, "remediate-then-rollback")

        first_review = plan.review_plans[0]
        self.assertEqual(first_review.cadence_days, 1)
        self.assertEqual(first_review.scope, "lightweight review probe")
        self.assertFalse(first_review.full_retest)
        self.assertEqual(first_review.max_prompts, 1)

    def test_execution_snapshot_keeps_stage_checkpoint_review_and_remediation_relation_explicit(self) -> None:
        orchestrator = CurriculumOrchestrator()
        plan = orchestrator.build_plan(
            target_id="target-01",
            baseline=self.baseline,
            source_material_available=True,
        )

        snapshot = orchestrator.build_execution_snapshot(
            plan,
            current_stage="Foundation",
        )

        self.assertEqual(snapshot.current_stage, "Foundation")
        self.assertEqual(snapshot.curriculum_progression, "0 completed / 1 current / 4 upcoming")
        self.assertEqual(
            [stage.stage_name for stage in snapshot.stage_progression],
            ["Foundation", "Core", "Application", "Reinforcement", "Review"],
        )
        self.assertEqual(
            [stage.stage_status for stage in snapshot.stage_progression],
            ["current", "upcoming", "upcoming", "upcoming", "upcoming"],
        )
        self.assertEqual(
            [stage.checkpoint_status for stage in snapshot.checkpoint_list],
            ["scheduled", "scheduled", "scheduled", "scheduled", "scheduled"],
        )
        self.assertEqual(
            snapshot.stage_progression[0].checkpoint_execution.next_action,
            "scheduled",
        )
        self.assertIn("lightweight probe", snapshot.review_status)
        self.assertIn("idle", snapshot.remediation_status)

        failed_snapshot = orchestrator.build_execution_snapshot(
            plan,
            current_stage="Foundation",
            checkpoint_failure_stage="Foundation",
        )
        self.assertEqual(failed_snapshot.stage_progression[0].checkpoint_status, "remediation_required")
        self.assertEqual(failed_snapshot.stage_progression[0].checkpoint_execution.next_action, "remediation")
        self.assertEqual(failed_snapshot.remediation_status, "remediation required before rollback")

    def test_checkpoint_failure_requires_remediation_before_rollback(self) -> None:
        orchestrator = CurriculumOrchestrator()
        loop = CheckpointLoop()
        plan = orchestrator.build_plan(
            target_id="target-01",
            baseline=self.baseline,
            source_material_available=True,
        )

        checkpoint_result = loop.evaluate_checkpoint(plan.checkpoint_plans[1], passed=False)

        self.assertEqual(checkpoint_result.next_action, "remediation")
        self.assertTrue(checkpoint_result.requires_remediation)
        self.assertFalse(checkpoint_result.rollback_allowed)
        self.assertEqual(checkpoint_result.rollback_order, "remediate-then-rollback")
        self.assertTrue(
            loop.checkpoint_passes(
                plan.checkpoint_plans[1],
                CheckpointAssessment(
                    coverage=0.80,
                    understanding=0.75,
                    application=0.70,
                ),
            )
        )
        self.assertTrue(loop.review_probe_is_lightweight(plan.review_plans[1]))

    def test_review_probe_stays_lightweight_and_distinct_from_full_retest(self) -> None:
        orchestrator = CurriculumOrchestrator()
        loop = CheckpointLoop()
        plan = orchestrator.build_plan(
            target_id="target-01",
            baseline=self.baseline,
            source_material_available=True,
        )

        probe = loop.build_review_probe(plan.review_plans[2])

        self.assertEqual(probe.question_count, 1)
        self.assertEqual(probe.feedback_mode, "immediate")
        self.assertFalse(probe.full_retest)
        self.assertEqual(probe.scope, "lightweight review probe")

    def test_curriculum_lifecycle_state_machine_separates_lifecycle_from_version_state(self) -> None:
        machine = CurriculumLifecycleStateMachine()

        approved = machine.transition(
            "curriculum-01",
            CurriculumLifecycleEvent(event_type="approve", trigger="curriculum approved"),
        )
        paused = machine.transition(
            "curriculum-01",
            CurriculumLifecycleEvent(event_type="pause", trigger="user pause"),
        )

        self.assertEqual(approved.previous_state, "draft")
        self.assertEqual(approved.current_state, "active")
        self.assertEqual(paused.current_state, "paused")
        self.assertEqual(machine.current_state("curriculum-01"), "paused")
        self.assertEqual(len(machine.history("curriculum-01")), 2)


if __name__ == "__main__":
    unittest.main()

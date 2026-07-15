from __future__ import annotations

import unittest

from learning_agent.runtime_policy import CheckpointAssessment, LEARNING_RUNTIME_POLICY


class RuntimePolicyTest(unittest.TestCase):
    def test_frozen_defaults_cover_runtime_judgment_thresholds_and_timing(self) -> None:
        policy = LEARNING_RUNTIME_POLICY

        self.assertEqual(policy.clarification.max_rounds, 5)
        self.assertEqual(policy.clarification.fallback_candidate_count, 3)
        self.assertEqual(policy.target_candidate_confidences(), (0.66, 0.55, 0.44))

        self.assertEqual(policy.conflict.confidence_threshold, 0.70)
        self.assertEqual(policy.conflict.escalation_threshold, 0.60)
        self.assertEqual(policy.review.cadence_days_by_stage, (1, 3, 2, 7, 14))
        self.assertEqual(policy.review.max_prompts, 1)
        self.assertFalse(policy.review.full_retest)

        self.assertEqual(policy.memory.short_term_ttl_hours, 24)
        self.assertEqual(policy.memory.clarification_candidate_ttl_hours, 48)
        self.assertEqual(policy.memory.draft_soft_decay_days, 7)
        self.assertEqual(policy.memory.long_term_soft_decay_days, 90)
        self.assertIsNone(policy.memory.long_term_expiration_days)
        self.assertEqual(policy.memory.validation_count_for_promotion, 2)

        self.assertEqual(policy.checkpoint.coverage_threshold, 0.80)
        self.assertEqual(policy.checkpoint.understanding_threshold, 0.75)
        self.assertEqual(policy.checkpoint.application_threshold, 0.70)
        self.assertEqual(policy.checkpoint.remediation_retry_limit, 1)

    def test_policy_helpers_drive_conflict_and_checkpoint_decisions(self) -> None:
        policy = LEARNING_RUNTIME_POLICY

        self.assertEqual(policy.review_cadence_days_for_stage("Foundation"), 1)
        self.assertEqual(policy.review_cadence_days_for_stage("Review"), 14)

        escalation = policy.should_escalate_conflict(0.59, risk_level="medium")
        self.assertTrue(escalation.escalate)
        self.assertEqual(escalation.fallback_action, "ask the user to decide")

        high_risk_escalation = policy.should_escalate_conflict(0.95, risk_level="high")
        self.assertTrue(high_risk_escalation.escalate)

        recommendation = policy.should_escalate_conflict(0.92, risk_level="low")
        self.assertFalse(recommendation.escalate)
        self.assertEqual(recommendation.fallback_action, "recommendation with user override")

        self.assertTrue(
            policy.checkpoint_passes(
                CheckpointAssessment(
                    coverage=0.80,
                    understanding=0.75,
                    application=0.70,
                )
            )
        )
        self.assertFalse(
            policy.checkpoint_passes(
                CheckpointAssessment(
                    coverage=0.79,
                    understanding=0.75,
                    application=0.70,
                )
            )
        )
        self.assertTrue(policy.short_term_memory_is_expired(24))
        self.assertFalse(policy.short_term_memory_is_expired(23))
        self.assertTrue(policy.clarification_candidate_is_expired(48))
        self.assertTrue(policy.draft_memory_should_soft_decay(7))
        self.assertTrue(policy.long_term_memory_should_soft_decay(90))


if __name__ == "__main__":
    unittest.main()

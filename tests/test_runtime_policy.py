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

    def test_frozen_token_budgets_cover_core_learning_steps_and_fallbacks(self) -> None:
        policy = LEARNING_RUNTIME_POLICY

        self.assertEqual(
            policy.token_budget_summary(),
            {
                "source_intake_max_tokens": 0,
                "extraction_max_tokens": 2048,
                "summarization_max_tokens": 1024,
                "draft_assembly_max_tokens": 1536,
                "review_probe_max_tokens": 256,
                "evaluation_max_tokens": 768,
            },
        )
        self.assertEqual(
            policy.token_budget_priority_summary(),
            {
                "token_saving_priority_steps": ("source intake", "review probe", "evaluation"),
                "quality_first_priority_steps": ("extraction", "summarization", "draft assembly"),
            },
        )

        source_intake = policy.token_budget.profile_for_step("source intake")
        extraction = policy.token_budget.profile_for_step("extraction")
        summarization = policy.token_budget.profile_for_step("summarization")
        draft_assembly = policy.token_budget.profile_for_step("draft assembly")
        draft_assembly_alias = policy.token_budget.profile_for_step("draft_assembly")
        review_probe = policy.token_budget.profile_for_step("review probe")
        evaluation = policy.token_budget.profile_for_step("evaluation")

        self.assertEqual(source_intake.max_tokens, 0)
        self.assertEqual(source_intake.priority, "token_saving")
        self.assertEqual(source_intake.backend_call_mode, "metadata-only intake")
        self.assertEqual(source_intake.ui_behavior, "show routing-only intake state")
        self.assertEqual(
            source_intake.fallback_strategy,
            "route without generation and defer any analysis to extraction",
        )

        self.assertEqual(extraction.max_tokens, 2048)
        self.assertEqual(extraction.priority, "quality_first")
        self.assertEqual(extraction.backend_call_mode, "chunked extraction")
        self.assertEqual(extraction.ui_behavior, "surface partial extraction status")
        self.assertEqual(extraction.fallback_strategy, "extract chunk by chunk and mark the result partial")

        self.assertEqual(summarization.max_tokens, 1024)
        self.assertEqual(summarization.priority, "quality_first")
        self.assertEqual(summarization.backend_call_mode, "compressed summary")
        self.assertEqual(summarization.ui_behavior, "show compressed-summary status")
        self.assertEqual(
            summarization.fallback_strategy,
            "collapse to bullet points and preserve citations",
        )

        self.assertEqual(draft_assembly.max_tokens, 1536)
        self.assertEqual(draft_assembly.priority, "quality_first")
        self.assertEqual(draft_assembly.backend_call_mode, "skeleton assembly")
        self.assertEqual(draft_assembly.ui_behavior, "surface draft-skeleton status")
        self.assertEqual(
            draft_assembly.fallback_strategy,
            "emit knowledge-point skeletons and defer canonical rewriting",
        )
        self.assertEqual(draft_assembly_alias.max_tokens, draft_assembly.max_tokens)
        self.assertEqual(draft_assembly_alias.priority, draft_assembly.priority)

        self.assertEqual(review_probe.max_tokens, 256)
        self.assertEqual(review_probe.priority, "token_saving")
        self.assertEqual(review_probe.backend_call_mode, "single probe")
        self.assertEqual(review_probe.ui_behavior, "keep the probe lightweight and immediate")
        self.assertEqual(
            review_probe.fallback_strategy,
            "ask one short question with immediate feedback and no full retest",
        )

        self.assertEqual(evaluation.max_tokens, 768)
        self.assertEqual(evaluation.priority, "token_saving")
        self.assertEqual(evaluation.backend_call_mode, "sampled evaluation")
        self.assertEqual(
            evaluation.ui_behavior,
            "label sampled evaluation and avoid exhaustive checks",
        )
        self.assertEqual(
            evaluation.fallback_strategy,
            "sample traces and skip exhaustive benchmark expansion",
        )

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

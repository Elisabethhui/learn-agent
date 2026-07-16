from __future__ import annotations

import unittest

from learning_agent.evaluation import EvaluationHarness


class EvaluationTraceabilityHarnessTest(unittest.TestCase):
    def test_blueprint_freezes_benchmark_composition_and_sampling_rules(self) -> None:
        harness = EvaluationHarness()

        blueprint = harness.blueprint()

        self.assertEqual(
            [layer.name for layer in blueprint.benchmark_layers],
            [
                "offline rubric evaluation",
                "interactive tutoring evaluation",
                "workflow evaluation",
                "traceability evaluation",
                "longitudinal learning evaluation",
            ],
        )
        self.assertEqual(
            [layer.scope for layer in blueprint.benchmark_layers],
            ["offline", "online", "online", "offline", "online"],
        )
        self.assertEqual(
            [layer.scenario_ids for layer in blueprint.benchmark_layers],
            [
                (
                    "clarification-vague-target",
                    "baseline-diagnostic-vector",
                    "curriculum-ordering",
                ),
                (
                    "checkpoint-false-pass",
                    "checkpoint-false-fail",
                    "review-delayed-probe",
                ),
                (
                    "curriculum-end-to-end",
                    "memory-noise-rejection",
                ),
                (
                    "source-lineage-audit",
                    "detach-rollback-cycle",
                ),
                (
                    "review-transfer-retention",
                    "memory-useful-promotion",
                    "target-change-adaptation",
                ),
            ],
        )
        self.assertEqual(
            [layer.sampling_rule for layer in blueprint.benchmark_layers],
            [
                "run the full fixed corpus on every release candidate and every schema change",
                "run the full corpus on release candidates; use a half-sample for routine regression runs",
                "run the full corpus on release candidates; sample by changed workflow surface during routine regression",
                "always run the full corpus when provenance, version history, or storage semantics change",
                "run the full corpus on release candidates and a staged sample on scheduled regressions",
            ],
        )
        self.assertEqual(
            [layer.acceptance_criteria for layer in blueprint.benchmark_layers],
            [
                (
                    "target intent converges by round five",
                    "baseline placement matches the diagnostic vector",
                    "curriculum stays prerequisite-first and actionable",
                ),
                (
                    "checkpointing separates mastery from non-mastery",
                    "review probes stay lightweight and delayed",
                    "feedback changes later recall or transfer",
                ),
                (
                    "end-to-end flow reaches the right stage",
                    "memory improves later personalization without pollution",
                ),
                (
                    "every canonical output preserves source lineage",
                    "detach removes active influence without losing provenance",
                    "rollback and restore preserve history",
                ),
                (
                    "delayed probes hold signal",
                    "adaptation after target change retains relevant history",
                    "memory remains useful over time",
                ),
            ],
        )
        self.assertEqual(
            blueprint.core_metrics,
            (
                "target clarification convergence",
                "baseline placement accuracy",
                "curriculum quality",
                "checkpoint effectiveness",
                "review retention",
                "memory usefulness",
                "source traceability",
                "detach / rollback correctness",
            ),
        )
        self.assertEqual(blueprint.guardrail_metrics, ("safety",))
        self.assertEqual(
            [dimension.name for dimension in blueprint.benchmark_dimensions],
            [
                "target clarification convergence",
                "baseline placement accuracy",
                "curriculum quality",
                "checkpoint effectiveness",
                "review retention",
                "memory usefulness",
                "source traceability",
                "detach / rollback correctness",
            ],
        )
        self.assertEqual(
            [dimension.minimum_score for dimension in blueprint.benchmark_dimensions],
            [0.80, 0.80, 0.85, 0.80, 0.75, 0.70, 1.00, 1.00],
        )
        self.assertEqual(blueprint.release_gate.release_threshold, 0.85)
        self.assertEqual(blueprint.release_gate.regression_threshold, 0.05)
        self.assertEqual(
            blueprint.release_gate.dimension_floors,
            {
                "target clarification convergence": 0.80,
                "baseline placement accuracy": 0.80,
                "curriculum quality": 0.85,
                "checkpoint effectiveness": 0.80,
                "review retention": 0.75,
                "memory usefulness": 0.70,
                "source traceability": 1.00,
                "detach / rollback correctness": 1.00,
            },
        )

    def test_blueprint_defines_trace_replay_and_offline_online_split(self) -> None:
        harness = EvaluationHarness()

        blueprint = harness.blueprint()

        self.assertTrue(blueprint.trace_replay.requires_structured_traces)
        self.assertTrue(blueprint.trace_replay.requires_provenance_chain)
        self.assertTrue(blueprint.trace_replay.requires_version_history)
        self.assertTrue(blueprint.trace_replay.requires_state_reconstruction)
        self.assertEqual(
            blueprint.trace_replay.replay_order,
            ("structured traces", "provenance chain", "version history", "state reconstruction"),
        )
        self.assertEqual(
            blueprint.offline_responsibilities,
            (
                "target clarification",
                "baseline placement",
                "curriculum quality",
                "source traceability",
            ),
        )
        self.assertEqual(
            blueprint.online_responsibilities,
            ("checkpoint effectiveness", "review retention", "memory usefulness", "adaptation under live usage"),
        )
        self.assertEqual(
            blueprint.source_traceability_checks,
            ("citation coverage", "detach correctness", "recompute correctness"),
        )
        self.assertEqual(
            blueprint.memory_utility_checks,
            ("validated promotion", "noise suppression", "scope isolation"),
        )
        self.assertEqual(
            blueprint.checkpoint_effectiveness_checks,
            ("mastery detection", "false pass rate", "false fail rate"),
        )

    def test_release_gate_uses_dimension_floors_and_regression_threshold(self) -> None:
        harness = EvaluationHarness()

        blueprint = harness.blueprint()

        passing_scores = {
            "target clarification convergence": 0.90,
            "baseline placement accuracy": 0.88,
            "curriculum quality": 0.91,
            "checkpoint effectiveness": 0.86,
            "review retention": 0.80,
            "memory usefulness": 0.74,
            "source traceability": 1.00,
            "detach / rollback correctness": 1.00,
        }
        self.assertTrue(blueprint.release_gate.can_release(passing_scores))

        failing_scores = dict(passing_scores)
        failing_scores["source traceability"] = 0.99
        self.assertFalse(blueprint.release_gate.can_release(failing_scores))

        previous_scores = {
            "target clarification convergence": 0.92,
            "baseline placement accuracy": 0.90,
            "curriculum quality": 0.93,
            "checkpoint effectiveness": 0.91,
            "review retention": 0.84,
            "memory usefulness": 0.76,
            "source traceability": 1.00,
            "detach / rollback correctness": 1.00,
        }
        regressed_scores = dict(previous_scores)
        regressed_scores["review retention"] = 0.76

        self.assertTrue(blueprint.release_gate.is_regression(previous_scores, regressed_scores))

    def test_replay_reads_runtime_jsonl_and_version_history(self) -> None:
        harness = EvaluationHarness()

        snapshot = harness.replay(
            runtime_jsonl=(
                '{"event_type":"transition","curriculum_id":"curriculum-01"}',
                '{"type":"promotion","contribution_id":"contrib-01"}',
            ),
            provenance_records=(
                {"contribution_id": "contrib-01"},
                {"contribution_id": "contrib-02", "supersedes_contribution_id": "contrib-01"},
            ),
            version_history=(
                {"version_id": "curriculum-01-v1", "status": "active"},
                {"version_id": "curriculum-01-v2", "status": "paused"},
            ),
        )

        self.assertEqual(snapshot.runtime_event_count, 2)
        self.assertEqual(snapshot.provenance_record_count, 2)
        self.assertEqual(snapshot.version_history_count, 2)
        self.assertEqual(snapshot.runtime_event_types, ("transition", "promotion"))
        self.assertEqual(snapshot.provenance_chain_ids, ("contrib-01", "contrib-02"))
        self.assertEqual(snapshot.version_history_states, ("active", "paused"))
        self.assertEqual(snapshot.latest_version_id, "curriculum-01-v2")
        self.assertTrue(snapshot.provenance_chain_valid)
        self.assertTrue(snapshot.state_reconstruction_valid)
        self.assertEqual(
            snapshot.replay_order,
            ("structured traces", "provenance chain", "version history", "state reconstruction"),
        )

    def test_audit_reports_layer_statuses_replay_and_hardening_state(self) -> None:
        harness = EvaluationHarness()

        report = harness.audit(
            runtime_jsonl=(
                '{"event_type":"clarification.rounds.recorded","event_id":"evt-0001"}',
                '{"event_type":"curriculum.shell.initialized","event_id":"evt-0002"}',
            ),
            provenance_records=(
                {"contribution_id": "contrib-001"},
                {"contribution_id": "contrib-002", "supersedes_contribution_id": "contrib-001"},
            ),
            version_history=(
                {"version_id": "curriculum-001-v1", "status": "branched", "target_label": "Learn AI"},
                {
                    "version_id": "curriculum-001-v2",
                    "status": "superseded",
                    "parent_version_id": "curriculum-001-v1",
                    "target_label": "Learn AI",
                },
            ),
            dimension_scores={
                "target clarification convergence": 0.90,
                "baseline placement accuracy": 0.88,
                "curriculum quality": 0.91,
                "checkpoint effectiveness": 0.86,
                "review retention": 0.80,
                "memory usefulness": 0.74,
                "source traceability": 1.00,
                "detach / rollback correctness": 1.00,
            },
        )

        self.assertTrue(report.release_gate_passed)
        self.assertEqual(report.hardening_status, "release-ready")
        self.assertTrue(report.trace_replay.provenance_chain_valid)
        self.assertTrue(report.trace_replay.state_reconstruction_valid)
        self.assertEqual(len(report.benchmark_layer_statuses), 5)
        self.assertEqual(report.benchmark_layer_statuses[0].status, "passed")
        self.assertEqual(report.benchmark_layer_statuses[3].status, "passed")
        self.assertEqual(report.version_diffs[0].change_type, "root")
        self.assertEqual(report.version_diffs[-1].change_type, "version")
        self.assertEqual([check.status for check in report.source_traceability_checks], ["pass", "pass", "pass"])
        self.assertEqual([check.status for check in report.checkpoint_effectiveness_checks], ["pass", "pass", "pass"])

    def test_audit_keeps_failure_reason_visible_for_invalid_trace_material(self) -> None:
        harness = EvaluationHarness()

        report = harness.audit(
            runtime_jsonl=(
                '{"event_type":"clarification.rounds.recorded","event_id":"evt-0001"}',
            ),
            provenance_records=(),
            version_history=(),
            dimension_scores={
                "target clarification convergence": 0.60,
                "baseline placement accuracy": 0.60,
                "curriculum quality": 0.60,
                "checkpoint effectiveness": 0.60,
                "review retention": 0.60,
                "memory usefulness": 0.60,
                "source traceability": 0.00,
                "detach / rollback correctness": 0.00,
            },
        )

        self.assertFalse(report.trace_replay.provenance_chain_valid)
        self.assertFalse(report.trace_replay.state_reconstruction_valid)
        self.assertEqual(report.hardening_status, "blocked: replay integrity incomplete")
        self.assertIn("provenance chain", report.failure_reason)


if __name__ == "__main__":
    unittest.main()

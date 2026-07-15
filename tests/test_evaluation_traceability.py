from __future__ import annotations

import unittest

from learning_agent.evaluation import EvaluationHarness


class EvaluationTraceabilityHarnessTest(unittest.TestCase):
    def test_blueprint_represents_layered_benchmark_stack_and_core_metrics(self) -> None:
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
            blueprint.core_metrics,
            (
                "target clarification convergence",
                "baseline placement accuracy",
                "curriculum quality",
                "checkpoint effectiveness",
                "review retention",
                "memory usefulness",
                "source traceability",
                "safety",
            ),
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
                "checkpoint effectiveness",
                "source traceability",
            ),
        )
        self.assertEqual(
            blueprint.online_responsibilities,
            ("review retention", "memory usefulness", "adaptation under live usage"),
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


if __name__ == "__main__":
    unittest.main()

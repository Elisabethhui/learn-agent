from __future__ import annotations

import unittest
from datetime import datetime, timezone

from learning_agent.runtime_shell import (
    InMemoryLearningAgentAdapter,
    LearningAgentAdapter,
    RuntimeEvent,
    build_mock_runtime_state,
    render_dashboard_html,
)


class RuntimeShellTest(unittest.TestCase):
    def test_mock_runtime_state_exposes_the_required_shell_panels(self) -> None:
        state = build_mock_runtime_state(
            now=datetime(2026, 7, 16, 9, 30, tzinfo=timezone.utc),
        )

        self.assertEqual(state.current_target.target_id, "target-clarified-001")
        self.assertEqual(state.baseline.baseline_id, "baseline-clarified-001")
        self.assertEqual(state.curriculum.lifecycle_state, "draft")
        self.assertEqual(state.curriculum.current_stage, "Core")
        self.assertEqual(state.curriculum.execution.current_stage, "Core")
        self.assertEqual(state.target_revision.revision_mode, "branch")
        self.assertEqual(state.target_revision.incoming_target.status, "incoming")
        self.assertEqual(
            [revision.state for revision in state.target_revision.revision_history],
            ["current", "incoming"],
        )
        self.assertEqual(
            [version.status for version in state.curriculum.version_chain],
            ["active", "superseded", "branched"],
        )
        self.assertEqual(
            [entry.bucket for entry in state.memory.entries],
            ["transient", "stable", "tombstone"],
        )
        self.assertEqual(
            [stage.stage_status for stage in state.curriculum.execution.stage_progression],
            ["completed", "current", "upcoming", "upcoming", "upcoming"],
        )
        self.assertEqual(len(state.curriculum.execution.stage_progression), 5)
        self.assertEqual(state.memory.validation_state, "unvalidated")
        self.assertEqual(state.provenance.attached_count, 1)
        self.assertEqual(state.provenance.detached_count, 1)
        self.assertEqual(state.provenance.recompute_pending_count, 1)
        self.assertEqual(len(state.provenance.source_materials), 2)
        self.assertEqual(len(state.provenance.contribution_records), 3)
        self.assertTrue(state.evaluation.audit_report.release_gate_passed)
        self.assertEqual(state.evaluation.audit_report.hardening_status, "release-ready")
        self.assertEqual(state.evaluation.audit_report.trace_replay.runtime_event_count, 5)
        self.assertEqual(state.evaluation.audit_report.version_diffs[-1].version_id, "curriculum-001-v3")
        self.assertEqual(len(state.event_log.entries), 5)
        self.assertEqual(state.adapter_boundary.read_methods, ("load_runtime_state()",))
        self.assertEqual(state.adapter_boundary.write_methods, ("append_event(event)",))

    def test_dashboard_rendering_exposes_all_visible_state_sections(self) -> None:
        state = build_mock_runtime_state()
        html = render_dashboard_html(state)

        for section in (
            'data-section="adapter-boundary"',
            'data-section="current-target"',
            'data-section="target-revision-history"',
            'data-section="target-clarification"',
            'data-section="baseline"',
            'data-section="curriculum-state"',
            'data-section="curriculum-version-chain"',
            'data-section="curriculum-execution"',
            'data-section="memory-state"',
            'data-section="source-materials"',
            'data-section="contribution-records"',
            'data-section="source-lineage"',
            'data-section="provenance-state"',
            'data-section="evaluation-audit"',
            'data-section="replay-trace"',
            'data-section="benchmark-layer-status"',
            'data-section="version-diff"',
            'data-section="event-timeline"',
        ):
            self.assertIn(section, html)

        self.assertIn("Current target", html)
        self.assertIn("Target revision history", html)
        self.assertIn("Incoming target", html)
        self.assertIn("Clarification conversation", html)
        self.assertIn("Candidate targets", html)
        self.assertIn("Recommended target", html)
        self.assertIn("Recommendation reason", html)
        self.assertIn("Target converged", html)
        self.assertIn("Baseline result", html)
        self.assertIn("Curriculum state", html)
        self.assertIn("Curriculum version chain", html)
        self.assertIn("Curriculum execution", html)
        self.assertIn("Curriculum progression", html)
        self.assertIn("Checkpoint list", html)
        self.assertIn("Review status", html)
        self.assertIn("Remediation status", html)
        self.assertIn("Memory state", html)
        self.assertIn("Stable / transient / tombstone", html)
        self.assertIn("资料列表", html)
        self.assertIn("Contribution record", html)
        self.assertIn("来源链路", html)
        self.assertIn("src-001", html)
        self.assertIn("src-002", html)
        self.assertIn("contrib-002", html)
        self.assertIn("recompute_pending", html)
        self.assertIn("Source chain", html)
        self.assertIn("Source / provenance state", html)
        self.assertIn("Audit report", html)
        self.assertIn("Replay trace", html)
        self.assertIn("Benchmark layer status", html)
        self.assertIn("Version diff", html)
        self.assertIn("Release gate / hardening", html)
        self.assertIn("Failure reason", html)
        self.assertIn("Event timeline", html)
        self.assertIn('data-event-id="evt-0001"', html)
        self.assertIn('data-event-id="evt-0005"', html)
        self.assertIn("Backend boundary", html)
        self.assertTrue(state.target_flow.target_converged)
        self.assertEqual(len(state.target_flow.candidate_targets), 3)

    def test_in_memory_adapter_appends_events_without_creating_new_schema(self) -> None:
        adapter = InMemoryLearningAgentAdapter(build_mock_runtime_state())

        before = adapter.load_runtime_state().event_log.entries
        adapter.append_event(
            RuntimeEvent(
                event_id="evt-0006",
                occurred_at=datetime(2026, 7, 16, 10, 0, tzinfo=timezone.utc),
                event_type="adapter.appended",
                severity="info",
                actor="system",
                title="Adapter append recorded",
                summary="The adapter boundary can receive an appended runtime event.",
                provenance_refs=("runtime-shell",),
                state_refs=("runtime",),
                payload={"surface": "event log"},
            )
        )

        after = adapter.load_runtime_state().event_log.entries
        self.assertEqual(len(after), len(before) + 1)
        self.assertEqual(after[-1].event_type, "adapter.appended")
        self.assertIsInstance(adapter, LearningAgentAdapter)


if __name__ == "__main__":
    unittest.main()

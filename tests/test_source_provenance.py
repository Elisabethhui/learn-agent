from __future__ import annotations

import unittest
from datetime import datetime, timezone
from pathlib import Path

from learning_agent.provenance import (
    ConflictRecord,
    ContributionGraph,
    ContributionRecord,
    SourceIntake,
)
from learning_agent.storage_contract import build_vault_layout


class SourceProvenanceTest(unittest.TestCase):
    def test_source_intake_routes_supported_sources_into_raw_zone(self) -> None:
        layout = build_vault_layout(Path("/vault"))
        intake = SourceIntake(layout)

        material = intake.ingest(
            source_material_id="src-01",
            source_type="pdf",
            origin_uri="file:///documents/notes.pdf",
            content_hash="sha256-acde1234",
            raw_suffix=".pdf",
            authorization_scope=("retain", "transform"),
        )

        self.assertEqual(material.source_material_id, "src-01")
        self.assertEqual(material.source_type, "pdf")
        self.assertEqual(material.raw_location, Path("/vault/07-sources/raw/src-01/sha256-acde1234.pdf"))
        self.assertEqual(material.ingest_status, "ingested")
        self.assertEqual(material.authorization_scope, ("retain", "transform"))

        with self.assertRaises(ValueError):
            intake.ingest(
                source_material_id="src-02",
                source_type="audio",
                origin_uri="file:///documents/audio.mp3",
                content_hash="sha256-bad",
                raw_suffix=".mp3",
            )

    def test_source_intake_accepts_website_link_aliases(self) -> None:
        layout = build_vault_layout(Path("/vault"))
        intake = SourceIntake(layout)

        material = intake.ingest(
            source_material_id="src-link",
            source_type="website link",
            origin_uri="https://example.com/lesson",
            content_hash="sha256-link",
            raw_suffix=".html",
        )

        self.assertEqual(material.source_type, "url")
        self.assertEqual(material.raw_location, Path("/vault/07-sources/raw/src-link/sha256-link.html"))

    def test_contribution_graph_detach_marks_descendants_for_recompute(self) -> None:
        graph = ContributionGraph()
        timestamp = datetime(2026, 7, 15, tzinfo=timezone.utc)

        root = ContributionRecord(
            contribution_id="contrib-root",
            source_material_id="src-01",
            plugin_id="web-fetch",
            plugin_version="1.0.0",
            retrieved_at=timestamp,
            confidence=0.92,
            transformation_lineage=("fetch", "normalize"),
            derived_entry_ids=("draft-1",),
        )
        child = ContributionRecord(
            contribution_id="contrib-child",
            source_material_id="src-01",
            plugin_id="draft-assembly",
            plugin_version="1.0.0",
            retrieved_at=timestamp,
            confidence=0.84,
            transformation_lineage=("fetch", "normalize", "draft"),
            derived_entry_ids=("draft-2",),
        )

        graph.attach(root)
        graph.attach(child, parent_ids=("contrib-root",))

        affected = graph.detach("contrib-root")

        self.assertEqual(affected, ("contrib-root", "contrib-child"))
        self.assertEqual(graph.node("contrib-root").status, "detached")
        self.assertTrue(graph.node("contrib-root").recompute_flag)
        self.assertEqual(graph.node("contrib-child").status, "recompute_pending")
        self.assertTrue(graph.node("contrib-child").recompute_flag)
        self.assertEqual(graph.pending_recompute(), ("contrib-root", "contrib-child"))

        graph.recompute("contrib-root")

        self.assertEqual(graph.node("contrib-root").status, "attached")
        self.assertFalse(graph.node("contrib-root").recompute_flag)
        self.assertEqual(graph.node("contrib-child").status, "recompute_pending")
        self.assertTrue(graph.node("contrib-child").recompute_flag)

        promote_diff = graph.promote("contrib-root")
        self.assertEqual(promote_diff.operation, "promote")
        self.assertEqual(graph.node("contrib-root").status, "promoted")
        self.assertEqual(graph.node("contrib-root").contribution.version, 4)
        self.assertEqual(graph.node("contrib-root").contribution.supersedes_contribution_id, "contrib-root:v3")

        restore_diff = graph.restore("contrib-root")
        self.assertEqual(restore_diff.operation, "restore")
        self.assertEqual(graph.node("contrib-root").status, "attached")
        self.assertEqual(graph.node("contrib-root").contribution.detach_state, "restored")
        self.assertEqual(graph.node("contrib-root").contribution.version, 5)
        self.assertEqual(graph.node("contrib-root").contribution.supersedes_contribution_id, "contrib-root:v4")

        rollback_diff = graph.rollback("contrib-root")
        self.assertEqual(rollback_diff.operation, "rollback")
        self.assertEqual(graph.node("contrib-root").contribution.version, 6)
        diff = graph.diff("contrib-root")
        self.assertEqual(diff.operation, "diff")
        self.assertTrue(diff.summary)

    def test_diff_requires_at_least_two_versions(self) -> None:
        graph = ContributionGraph()
        timestamp = datetime(2026, 7, 15, tzinfo=timezone.utc)
        graph.attach(
            ContributionRecord(
                contribution_id="contrib-single",
                source_material_id="src-01",
                plugin_id="web-fetch",
                plugin_version="1.0.0",
                retrieved_at=timestamp,
                confidence=0.9,
                transformation_lineage=("fetch",),
                derived_entry_ids=("draft-1",),
            )
        )

        with self.assertRaises(ValueError):
            graph.diff("contrib-single")

    def test_conflict_record_prefers_user_choice_over_external_recommendation(self) -> None:
        record = ConflictRecord(
            conflict_id="conflict-1",
            subject_id="kp-1",
            source_claims=("source says breadth-first search is best",),
            external_claims=("external knowledge recommends depth-first search",),
            recommended_choice="external",
            user_choice="source",
            resolution_status="resolved",
            rationale="The uploaded material is the intended reference for this target.",
        )

        self.assertEqual(record.resolved_choice(), "source")
        self.assertTrue(record.is_resolved())


if __name__ == "__main__":
    unittest.main()

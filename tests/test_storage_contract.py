from __future__ import annotations

import unittest
from pathlib import Path

from learning_agent.storage_contract import (
    StorageContract,
    StorageZone,
    build_vault_layout,
)


class StorageContractTest(unittest.TestCase):
    def test_vault_layout_separates_storage_mediums(self) -> None:
        layout = build_vault_layout(Path("/vault"))

        self.assertEqual(layout.zone_path(StorageZone.INBOX), Path("/vault/00-inbox"))
        self.assertEqual(layout.zone_path(StorageZone.TARGETS_ACTIVE), Path("/vault/01-targets/active"))
        self.assertEqual(layout.zone_path(StorageZone.BASELINE), Path("/vault/02-baseline"))
        self.assertEqual(layout.zone_path(StorageZone.DRAFT), Path("/vault/03-draft"))
        self.assertEqual(layout.zone_path(StorageZone.CANONICAL), Path("/vault/04-canonical"))
        self.assertEqual(layout.zone_path(StorageZone.CURRICULUM_ACTIVE), Path("/vault/05-curriculum/active"))
        self.assertEqual(
            layout.zone_path(StorageZone.SHORT_TERM_MEMORY), Path("/vault/06-memory/short-term")
        )
        self.assertEqual(
            layout.zone_path(StorageZone.LONG_TERM_MEMORY), Path("/vault/06-memory/long-term")
        )
        self.assertEqual(layout.zone_path(StorageZone.SOURCES_RAW), Path("/vault/07-sources/raw"))
        self.assertEqual(layout.zone_path(StorageZone.CONTRIBUTION_GRAPH), Path("/vault/08-contribution-graph"))
        self.assertEqual(layout.zone_path(StorageZone.EVENTS), Path("/vault/09-events"))
        self.assertEqual(layout.zone_path(StorageZone.INDEXES), Path("/vault/10-index"))

    def test_markdown_paths_are_versioned_by_filename_and_use_frontmatter_keys(self) -> None:
        contract = StorageContract.default()
        layout = build_vault_layout(Path("/vault"))

        self.assertEqual(
            contract.markdown_frontmatter_keys,
            (
                "id",
                "type",
                "version",
                "status",
                "created_at",
                "updated_at",
                "source_refs",
                "parent_id",
                "tags",
                "confidence",
            ),
        )
        self.assertEqual(
            contract.naming_conventions.identifier,
            "opaque lowercase ids; no semantic meaning in filenames",
        )
        self.assertEqual(
            contract.naming_conventions.timestamp,
            "RFC3339 UTC timestamps with a Z suffix",
        )
        self.assertEqual(
            contract.naming_conventions.reference,
            "vault-relative paths or stable entity ids, never absolute filesystem paths",
        )
        self.assertEqual(
            contract.naming_conventions.version,
            "positive integers starting at 1; versioned filenames use --vN",
        )

        self.assertEqual(
            layout.markdown_path("draft", "knowledge-point", "kp-01", version=2),
            Path("/vault/03-draft/knowledge-point/kp-01--v2.md"),
        )
        self.assertEqual(
            layout.markdown_path("canonical", "conflict-record", "conflict-9"),
            Path("/vault/04-canonical/conflict-record/conflict-9.md"),
        )

    def test_jsonl_sqlite_and_raw_payload_paths_are_not_interchangeable(self) -> None:
        layout = build_vault_layout(Path("/vault"))

        self.assertEqual(
            layout.jsonl_path("execution-trace", "2026-07-15"),
            Path("/vault/09-events/execution-trace/2026-07-15.jsonl"),
        )
        self.assertEqual(
            layout.sqlite_index_path("knowledge-index"),
            Path("/vault/10-index/knowledge-index.sqlite3"),
        )
        self.assertEqual(
            layout.raw_payload_path("src-01", "sha256-acde1234", ".pdf"),
            Path("/vault/07-sources/raw/src-01/sha256-acde1234.pdf"),
        )

    def test_storage_permissions_are_explicit_and_role_scoped(self) -> None:
        contract = StorageContract.default()

        raw = contract.boundary("raw_payload")
        runtime = contract.boundary("runtime_jsonl")
        sqlite = contract.boundary("sqlite_index")

        self.assertEqual(raw.write_roles, ("source-intake",))
        self.assertEqual(raw.read_roles, ("extraction", "provenance", "human"))
        self.assertTrue(raw.append_only)
        self.assertFalse(raw.human_editable)

        self.assertEqual(runtime.write_roles, ("runtime",))
        self.assertEqual(runtime.read_roles, ("observability", "human"))
        self.assertTrue(runtime.append_only)
        self.assertFalse(runtime.human_editable)

        self.assertEqual(sqlite.write_roles, ("indexer",))
        self.assertEqual(sqlite.read_roles, ("query", "retrieval", "human"))
        self.assertFalse(sqlite.append_only)
        self.assertFalse(sqlite.human_editable)


if __name__ == "__main__":
    unittest.main()

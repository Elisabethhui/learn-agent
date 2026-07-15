from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Mapping


class StorageZone(Enum):
    INBOX = "00-inbox"
    RAW = "10-raw"
    DRAFT = "20-draft"
    CANONICAL = "30-canonical"
    SHORT_TERM_MEMORY = "40-memory/short-term"
    LONG_TERM_MEMORY = "50-memory/long-term"
    PROVENANCE = "60-provenance"
    RUNTIME_LOGS = "70-runtime/events"
    INDEXES = "80-index/sqlite"

    @property
    def relative_path(self) -> Path:
        return Path(self.value)


@dataclass(frozen=True)
class AccessPolicy:
    read_roles: tuple[str, ...]
    write_roles: tuple[str, ...]
    append_only: bool
    human_editable: bool
    notes: str


@dataclass(frozen=True)
class NamingConventions:
    identifier: str
    timestamp: str
    reference: str
    version: str


@dataclass(frozen=True)
class StorageContract:
    markdown_frontmatter_keys: tuple[str, ...]
    naming_conventions: NamingConventions
    boundaries: Mapping[str, AccessPolicy]

    @classmethod
    def default(cls) -> "StorageContract":
        return cls(
            markdown_frontmatter_keys=(
                "id",
                "kind",
                "version",
                "created_at",
                "updated_at",
                "source_refs",
                "status",
            ),
            naming_conventions=NamingConventions(
                identifier="opaque lowercase ids; no semantic meaning in filenames",
                timestamp="RFC3339 UTC timestamps with a Z suffix",
                reference="vault-relative paths or stable entity ids, never absolute filesystem paths",
                version="positive integers starting at 1; versioned filenames use --vN",
            ),
            boundaries={
                "markdown": AccessPolicy(
                    read_roles=("human", "agent"),
                    write_roles=("draft-assembly", "canonical-promotion", "memory-update"),
                    append_only=False,
                    human_editable=True,
                    notes="Markdown is the human-readable record format; frontmatter carries machine metadata.",
                ),
                "raw_payload": AccessPolicy(
                    read_roles=("extraction", "provenance", "human"),
                    write_roles=("source-intake",),
                    append_only=True,
                    human_editable=False,
                    notes="Raw payloads preserve original bytes and are never rewritten in place.",
                ),
                "runtime_jsonl": AccessPolicy(
                    read_roles=("observability", "human"),
                    write_roles=("runtime",),
                    append_only=True,
                    human_editable=False,
                    notes="JSONL is append-only event storage for replay and debugging.",
                ),
                "sqlite_index": AccessPolicy(
                    read_roles=("query", "retrieval", "human"),
                    write_roles=("indexer",),
                    append_only=False,
                    human_editable=False,
                    notes="SQLite is a regenerable cache, not a source of truth.",
                ),
            },
        )

    def boundary(self, name: str) -> AccessPolicy:
        return self.boundaries[name]


@dataclass(frozen=True)
class VaultLayout:
    root: Path

    def zone_path(self, zone: StorageZone) -> Path:
        return self.root / zone.relative_path

    def markdown_path(
        self,
        zone: str | StorageZone,
        kind: str,
        note_id: str,
        *,
        version: int | None = None,
    ) -> Path:
        zone_path = self._resolve_zone(zone)
        filename = f"{note_id}--v{version}.md" if version is not None else f"{note_id}.md"
        return zone_path / kind / filename

    def raw_payload_path(self, source_material_id: str, content_hash: str, suffix: str) -> Path:
        normalized_suffix = suffix if suffix.startswith(".") else f".{suffix}"
        return self.zone_path(StorageZone.RAW) / source_material_id / f"{content_hash}{normalized_suffix}"

    def jsonl_path(self, stream_name: str, day: str | date | datetime) -> Path:
        normalized_day = self._normalize_day(day)
        return self.zone_path(StorageZone.RUNTIME_LOGS) / stream_name / f"{normalized_day}.jsonl"

    def sqlite_index_path(self, index_name: str) -> Path:
        return self.zone_path(StorageZone.INDEXES) / f"{index_name}.sqlite3"

    def _resolve_zone(self, zone: str | StorageZone) -> Path:
        if isinstance(zone, StorageZone):
            return self.zone_path(zone)

        zone_name = zone.lower()
        zone_map = {
            "inbox": StorageZone.INBOX,
            "raw": StorageZone.RAW,
            "draft": StorageZone.DRAFT,
            "canonical": StorageZone.CANONICAL,
            "short-term-memory": StorageZone.SHORT_TERM_MEMORY,
            "long-term-memory": StorageZone.LONG_TERM_MEMORY,
            "provenance": StorageZone.PROVENANCE,
            "runtime-logs": StorageZone.RUNTIME_LOGS,
            "indexes": StorageZone.INDEXES,
        }
        try:
            return self.zone_path(zone_map[zone_name])
        except KeyError as error:
            raise ValueError(f"unknown storage zone: {zone}") from error

    @staticmethod
    def _normalize_day(day: str | date | datetime) -> str:
        if isinstance(day, datetime):
            return day.date().isoformat()
        if isinstance(day, date):
            return day.isoformat()
        return date.fromisoformat(day).isoformat()


def build_vault_layout(root: Path) -> VaultLayout:
    return VaultLayout(root=Path(root))

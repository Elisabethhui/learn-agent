from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence

from .storage_contract import VaultLayout


SUPPORTED_SOURCE_TYPES = ("pdf", "image", "scan", "url")
SOURCE_TYPE_ALIASES = {
    "website link": "url",
    "website-link": "url",
}


@dataclass(frozen=True)
class SourceMaterial:
    source_material_id: str
    source_type: str
    origin_uri: str
    content_hash: str
    raw_location: Path
    authorization_scope: tuple[str, ...]
    ingest_status: str


class SourceIntake:
    def __init__(self, vault_layout: VaultLayout):
        self._vault_layout = vault_layout

    def ingest(
        self,
        *,
        source_material_id: str,
        source_type: str,
        origin_uri: str,
        content_hash: str,
        raw_suffix: str,
        authorization_scope: Sequence[str] = (),
        ingest_status: str = "ingested",
    ) -> SourceMaterial:
        normalized_source_type = self.normalize_source_type(source_type)
        if normalized_source_type not in SUPPORTED_SOURCE_TYPES:
            raise ValueError(f"unsupported source type: {source_type}")

        return SourceMaterial(
            source_material_id=source_material_id,
            source_type=normalized_source_type,
            origin_uri=origin_uri,
            content_hash=content_hash,
            raw_location=self._vault_layout.raw_payload_path(source_material_id, content_hash, raw_suffix),
            authorization_scope=tuple(authorization_scope),
            ingest_status=ingest_status,
        )

    @staticmethod
    def normalize_source_type(source_type: str) -> str:
        normalized_source_type = source_type.strip().lower()
        return SOURCE_TYPE_ALIASES.get(normalized_source_type, normalized_source_type)


@dataclass(frozen=True)
class ContributionRecord:
    contribution_id: str
    source_material_id: str
    plugin_id: str
    plugin_version: str
    retrieved_at: datetime
    confidence: float
    transformation_lineage: tuple[str, ...]
    derived_entry_ids: tuple[str, ...]
    detach_state: str = "attached"
    supersedes_contribution_id: str | None = None
    version: int = 1

    def detached(self) -> "ContributionRecord":
        return replace(self, detach_state="detached")

    def marked_for_recompute(self) -> "ContributionRecord":
        return replace(self, detach_state="recompute_pending")

    def attached(self) -> "ContributionRecord":
        return replace(self, detach_state="attached")


@dataclass(frozen=True)
class ContributionDiff:
    contribution_id: str
    base_version: int | None
    new_version: int | None
    operation: str
    affected_entry_ids: tuple[str, ...]
    summary: str
    created_at: datetime


@dataclass
class ContributionGraphNode:
    node_id: str
    contribution: ContributionRecord
    parent_ids: tuple[str, ...] = ()
    child_ids: tuple[str, ...] = ()
    status: str = "attached"
    recompute_flag: bool = False
    history: tuple[ContributionRecord, ...] = ()


@dataclass(frozen=True)
class ConflictRecord:
    conflict_id: str
    subject_id: str
    source_claims: tuple[str, ...]
    external_claims: tuple[str, ...]
    recommended_choice: str
    user_choice: str | None
    resolution_status: str
    rationale: str

    def resolved_choice(self) -> str:
        if self.user_choice:
            return self.user_choice
        return self.recommended_choice

    def is_resolved(self) -> bool:
        return self.resolution_status == "resolved" and self.resolved_choice() != ""


class ContributionGraph:
    def __init__(self) -> None:
        self._nodes: dict[str, ContributionGraphNode] = {}

    def attach(self, contribution: ContributionRecord, *, parent_ids: Sequence[str] = ()) -> ContributionGraphNode:
        if contribution.contribution_id in self._nodes:
            raise ValueError(f"contribution already attached: {contribution.contribution_id}")

        normalized_parent_ids = tuple(parent_ids)
        for parent_id in normalized_parent_ids:
            if parent_id not in self._nodes:
                raise KeyError(f"unknown parent contribution: {parent_id}")

        node = ContributionGraphNode(
            node_id=contribution.contribution_id,
            contribution=contribution,
            parent_ids=normalized_parent_ids,
            history=(contribution,),
        )
        self._nodes[node.node_id] = node

        for parent_id in normalized_parent_ids:
            parent = self._nodes[parent_id]
            parent.child_ids = self._append_unique(parent.child_ids, node.node_id)

        return node

    def detach(self, contribution_id: str) -> tuple[str, ...]:
        root = self.node(contribution_id)
        affected_ids = self._descendants_inclusive(contribution_id)

        root.status = "detached"
        root.recompute_flag = True
        root.contribution = self._with_lineage(root.contribution, detach_state="detached")
        root.history = (*root.history, root.contribution)

        for descendant_id in affected_ids[1:]:
            node = self.node(descendant_id)
            node.status = "recompute_pending"
            node.recompute_flag = True
            node.contribution = self._with_lineage(node.contribution, detach_state="recompute_pending")
            node.history = (*node.history, node.contribution)

        return affected_ids

    def recompute(self, contribution_id: str) -> ContributionGraphNode:
        node = self.node(contribution_id)
        if not node.recompute_flag:
            raise ValueError(f"contribution is not marked for recompute: {contribution_id}")

        node.status = "attached"
        node.recompute_flag = False
        node.contribution = self._with_lineage(node.contribution, detach_state="attached")
        node.history = (*node.history, node.contribution)
        return node

    def promote(self, contribution_id: str, *, summary: str = "promote contribution into canonical lineage") -> ContributionDiff:
        node = self.node(contribution_id)
        promoted = self._with_lineage(node.contribution, detach_state="promoted")
        node.status = "promoted"
        node.recompute_flag = False
        node.contribution = promoted
        node.history = (*node.history, promoted)
        return ContributionDiff(
            contribution_id=contribution_id,
            base_version=promoted.version - 1,
            new_version=promoted.version,
            operation="promote",
            affected_entry_ids=promoted.derived_entry_ids,
            summary=summary,
            created_at=datetime.now(timezone.utc),
        )

    def restore(self, contribution_id: str) -> ContributionDiff:
        node = self.node(contribution_id)
        restored = self._with_lineage(node.contribution, detach_state="restored")
        node.status = "attached"
        node.recompute_flag = False
        node.contribution = restored
        node.history = (*node.history, restored)
        return ContributionDiff(
            contribution_id=contribution_id,
            base_version=restored.version - 1,
            new_version=restored.version,
            operation="restore",
            affected_entry_ids=restored.derived_entry_ids,
            summary="restore detached contribution",
            created_at=datetime.now(timezone.utc),
        )

    def rollback(self, contribution_id: str, *, target_version: int | None = None) -> ContributionDiff:
        node = self.node(contribution_id)
        if len(node.history) < 2:
            raise ValueError(f"no prior contribution version to roll back to: {contribution_id}")

        if target_version is None:
            target_record = node.history[-2]
        else:
            matching = [record for record in node.history if record.version == target_version]
            if not matching:
                raise KeyError(f"unknown contribution version: {contribution_id} v{target_version}")
            target_record = matching[-1]

        rolled_back = replace(
            target_record,
            detach_state="attached",
            version=node.contribution.version + 1,
            supersedes_contribution_id=self._version_ref(node.contribution),
        )
        node.status = "attached"
        node.recompute_flag = False
        node.contribution = rolled_back
        node.history = (*node.history, rolled_back)
        return ContributionDiff(
            contribution_id=contribution_id,
            base_version=node.history[-2].version if len(node.history) >= 2 else None,
            new_version=rolled_back.version,
            operation="rollback",
            affected_entry_ids=rolled_back.derived_entry_ids,
            summary="rollback contribution to a prior version",
            created_at=datetime.now(timezone.utc),
        )

    def diff(
        self,
        contribution_id: str,
        *,
        left_version: int | None = None,
        right_version: int | None = None,
    ) -> ContributionDiff:
        node = self.node(contribution_id)
        if left_version is None and len(node.history) < 2:
            raise ValueError(f"no prior contribution version to diff for: {contribution_id}")

        left_record = self._record_for_version(node, left_version, fallback_index=-2)
        right_record = self._record_for_version(node, right_version, fallback_index=-1)
        field_changes = self._field_changes(left_record, right_record)
        summary = ", ".join(field_changes) if field_changes else "no contribution changes"
        return ContributionDiff(
            contribution_id=contribution_id,
            base_version=left_record.version,
            new_version=right_record.version,
            operation="diff",
            affected_entry_ids=right_record.derived_entry_ids,
            summary=summary,
            created_at=datetime.now(timezone.utc),
        )

    def pending_recompute(self) -> tuple[str, ...]:
        return tuple(node_id for node_id, node in self._nodes.items() if node.recompute_flag)

    def node(self, contribution_id: str) -> ContributionGraphNode:
        try:
            return self._nodes[contribution_id]
        except KeyError as error:
            raise KeyError(f"unknown contribution: {contribution_id}") from error

    def _descendants_inclusive(self, contribution_id: str) -> tuple[str, ...]:
        seen: list[str] = []
        queue: deque[str] = deque([contribution_id])

        while queue:
            node_id = queue.popleft()
            if node_id in seen:
                continue
            seen.append(node_id)
            queue.extend(self.node(node_id).child_ids)

        return tuple(seen)

    @staticmethod
    def _record_for_version(
        node: ContributionGraphNode,
        version: int | None,
        *,
        fallback_index: int,
    ) -> ContributionRecord:
        if version is not None:
            matching = [record for record in node.history if record.version == version]
            if not matching:
                raise KeyError(f"unknown contribution version: {node.node_id} v{version}")
            return matching[-1]

        if not node.history:
            raise ValueError(f"no history available for contribution: {node.node_id}")
        return node.history[fallback_index]

    @staticmethod
    def _field_changes(left: ContributionRecord, right: ContributionRecord) -> tuple[str, ...]:
        changes: list[str] = []
        if left.detach_state != right.detach_state:
            changes.append(f"detach_state: {left.detach_state} -> {right.detach_state}")
        if left.confidence != right.confidence:
            changes.append(f"confidence: {left.confidence} -> {right.confidence}")
        if left.derived_entry_ids != right.derived_entry_ids:
            changes.append("derived_entry_ids changed")
        if left.transformation_lineage != right.transformation_lineage:
            changes.append("transformation_lineage changed")
        if left.supersedes_contribution_id != right.supersedes_contribution_id:
            changes.append("supersedes_contribution_id changed")
        return tuple(changes)

    @staticmethod
    def _version_ref(record: ContributionRecord) -> str:
        return f"{record.contribution_id}:v{record.version}"

    def _with_lineage(self, record: ContributionRecord, *, detach_state: str) -> ContributionRecord:
        previous_ref = self._version_ref(record)
        return replace(
            record,
            detach_state=detach_state,
            version=record.version + 1,
            supersedes_contribution_id=previous_ref,
        )

    @staticmethod
    def _append_unique(values: Iterable[str], item: str) -> tuple[str, ...]:
        existing = list(values)
        if item not in existing:
            existing.append(item)
        return tuple(existing)

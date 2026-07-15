from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

from .storage_contract import VaultLayout


SUPPORTED_SOURCE_TYPES = ("pdf", "image", "scan", "url")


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
        normalized_source_type = source_type.strip().lower()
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

    def detached(self) -> "ContributionRecord":
        return replace(self, detach_state="detached")

    def marked_for_recompute(self) -> "ContributionRecord":
        return replace(self, detach_state="recompute_pending")

    def attached(self) -> "ContributionRecord":
        return replace(self, detach_state="attached")


@dataclass
class ContributionGraphNode:
    node_id: str
    contribution: ContributionRecord
    parent_ids: tuple[str, ...] = ()
    child_ids: tuple[str, ...] = ()
    status: str = "attached"
    recompute_flag: bool = False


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
        root.contribution = root.contribution.detached()

        for descendant_id in affected_ids[1:]:
            node = self.node(descendant_id)
            node.status = "recompute_pending"
            node.recompute_flag = True
            node.contribution = node.contribution.marked_for_recompute()

        return affected_ids

    def recompute(self, contribution_id: str) -> ContributionGraphNode:
        node = self.node(contribution_id)
        if not node.recompute_flag:
            raise ValueError(f"contribution is not marked for recompute: {contribution_id}")

        node.status = "attached"
        node.recompute_flag = False
        node.contribution = node.contribution.attached()
        return node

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
    def _append_unique(values: Iterable[str], item: str) -> tuple[str, ...]:
        existing = list(values)
        if item not in existing:
            existing.append(item)
        return tuple(existing)

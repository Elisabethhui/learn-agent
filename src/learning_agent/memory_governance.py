from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from .runtime_policy import LEARNING_RUNTIME_POLICY


MemorySensitivity = Literal["stable", "sensitive"]
MemoryVisibility = Literal["shared", "isolated"]
MemoryStatus = Literal["active", "superseded", "archived", "deleted"]
MemoryDestination = Literal["short-term", "long-term", "isolated-long-term", "discard"]


@dataclass(frozen=True)
class MemoryProposal:
    memory_id: str
    content: str
    sensitivity: MemorySensitivity
    validation_count: int = 0
    user_confirmed: bool = False
    explicit_sensitive_request: bool = False
    provenance: tuple[str, ...] = ()
    scope: str = "global"


@dataclass(frozen=True)
class MemoryDecision:
    destination: MemoryDestination
    reason: str


@dataclass(frozen=True)
class MemoryEntry:
    memory_id: str
    version: int
    content: str
    storage_tier: Literal["short-term", "long-term"]
    sensitivity: MemorySensitivity
    visibility: MemoryVisibility
    scope: str
    status: MemoryStatus
    provenance: tuple[str, ...]
    superseded_by_version: int | None = None
    correction_reason: str | None = None
    archive_reason: str | None = None
    deletion_reason: str | None = None


class MemoryGovernanceStore:
    def __init__(self) -> None:
        self._entries: dict[str, list[MemoryEntry]] = {}

    def decide(self, proposal: MemoryProposal) -> MemoryDecision:
        if not proposal.content.strip():
            return MemoryDecision(destination="discard", reason="Empty memory content should not be retained.")

        validated = self._is_validated(proposal)

        if proposal.sensitivity == "sensitive":
            if proposal.explicit_sensitive_request and validated:
                return MemoryDecision(
                    destination="isolated-long-term",
                    reason=(
                        "sensitive memory is only retained in isolated long-term storage when the user explicitly "
                        "requests it and the memory is validated."
                    ),
                )
            return MemoryDecision(
                destination="short-term",
                reason="sensitive memory stays in short-term storage unless the user explicitly requests retention.",
            )

        if validated:
            return MemoryDecision(
                destination="long-term",
                reason=(
                    "stable memory that is user-confirmed or repeatedly validated can be promoted to long-term "
                    "storage."
                ),
            )

        return MemoryDecision(
            destination="short-term",
            reason="unstable memory stays in short-term storage until it is confirmed or repeatedly validated.",
        )

    def submit(self, proposal: MemoryProposal) -> MemoryEntry:
        decision = self.decide(proposal)
        if decision.destination == "discard":
            raise ValueError("discarded memory is not stored")

        if decision.destination == "isolated-long-term":
            storage_tier = "long-term"
            visibility = "isolated"
        elif decision.destination == "long-term":
            storage_tier = "long-term"
            visibility = "shared"
        else:
            storage_tier = "short-term"
            visibility = "shared"

        entry = MemoryEntry(
            memory_id=proposal.memory_id,
            version=1,
            content=proposal.content,
            storage_tier=storage_tier,
            sensitivity=proposal.sensitivity,
            visibility=visibility,
            scope=proposal.scope,
            status="active",
            provenance=proposal.provenance,
        )
        self._entries.setdefault(proposal.memory_id, []).append(entry)
        return entry

    def promote(self, proposal: MemoryProposal) -> MemoryEntry:
        decision = self.decide(proposal)
        if decision.destination not in ("long-term", "isolated-long-term"):
            raise ValueError("memory cannot be promoted until it is stable, validated, and user-confirmed when required")
        return self.submit(proposal)

    def view(self, memory_id: str, version: int | None = None) -> MemoryEntry:
        versions = self._entries.get(memory_id)
        if not versions:
            raise KeyError(f"unknown memory: {memory_id}")

        if version is None:
            for entry in reversed(versions):
                if entry.status == "active":
                    return entry
            raise KeyError(f"memory is not active: {memory_id}")

        for entry in versions:
            if entry.version == version:
                return entry

        raise KeyError(f"unknown memory version: {memory_id} v{version}")

    def correct(self, memory_id: str, content: str, *, rationale: str) -> MemoryEntry:
        return self.supersede(memory_id, content, rationale=rationale)

    def supersede(self, memory_id: str, content: str, *, rationale: str) -> MemoryEntry:
        current = self.view(memory_id)
        next_version = current.version + 1
        updated = MemoryEntry(
            memory_id=current.memory_id,
            version=next_version,
            content=content,
            storage_tier=current.storage_tier,
            sensitivity=current.sensitivity,
            visibility=current.visibility,
            scope=current.scope,
            status="active",
            provenance=(*current.provenance, f"correction:{rationale}"),
        )

        superseded = replace(
            current,
            status="superseded",
            superseded_by_version=next_version,
            correction_reason=rationale,
        )
        self._replace_version(memory_id, current.version, superseded)
        self._entries[memory_id].append(updated)
        return updated

    def archive(self, memory_id: str, *, rationale: str) -> MemoryEntry:
        current = self.view(memory_id)
        archived = replace(
            current,
            status="archived",
            archive_reason=rationale,
        )
        self._replace_version(memory_id, current.version, archived)
        return archived

    def delete(self, memory_id: str) -> MemoryEntry:
        current = self.view(memory_id)
        deleted = replace(
            current,
            status="deleted",
            deletion_reason="user-request",
        )
        self._replace_version(memory_id, current.version, deleted)
        return deleted

    def tombstone(self, memory_id: str) -> MemoryEntry:
        return self.delete(memory_id)

    def isolate(self, memory_id: str, *, scope: str) -> MemoryEntry:
        current = self.view(memory_id)
        isolated = replace(
            current,
            visibility="isolated",
            scope=scope,
        )
        self._replace_version(memory_id, current.version, isolated)
        return isolated

    def active_entries(self) -> tuple[MemoryEntry, ...]:
        return self._collect_entries(status="active")

    def retrievable_entries(self, *, scope: str | None = None) -> tuple[MemoryEntry, ...]:
        entries = self._collect_entries(status="active")
        return tuple(
            entry
            for entry in entries
            if entry.visibility == "shared" or (scope is not None and entry.visibility == "isolated" and entry.scope == scope)
        )

    def _replace_version(self, memory_id: str, version: int, replacement: MemoryEntry) -> None:
        versions = self._entries[memory_id]
        for index, entry in enumerate(versions):
            if entry.version == version:
                versions[index] = replacement
                return
        raise KeyError(f"unknown memory version: {memory_id} v{version}")

    def _collect_entries(self, *, status: MemoryStatus) -> tuple[MemoryEntry, ...]:
        collected = [entry for versions in self._entries.values() for entry in versions if entry.status == status]
        return tuple(sorted(collected, key=lambda entry: (entry.memory_id, entry.version)))

    @staticmethod
    def _is_validated(proposal: MemoryProposal) -> bool:
        return proposal.user_confirmed or proposal.validation_count >= LEARNING_RUNTIME_POLICY.memory.validation_count_for_promotion

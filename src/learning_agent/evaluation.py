from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class BenchmarkLayer:
    name: str
    scope: str
    primary_metrics: tuple[str, ...]


@dataclass(frozen=True)
class TraceReplayContract:
    requires_structured_traces: bool
    requires_provenance_chain: bool
    requires_version_history: bool
    requires_state_reconstruction: bool
    replay_order: tuple[str, ...]


@dataclass(frozen=True)
class EvaluationBlueprint:
    benchmark_layers: tuple[BenchmarkLayer, ...]
    core_metrics: tuple[str, ...]
    offline_responsibilities: tuple[str, ...]
    online_responsibilities: tuple[str, ...]
    trace_replay: TraceReplayContract
    source_traceability_checks: tuple[str, ...]
    memory_utility_checks: tuple[str, ...]
    checkpoint_effectiveness_checks: tuple[str, ...]


@dataclass(frozen=True)
class TraceReplaySnapshot:
    runtime_event_count: int
    provenance_record_count: int
    version_history_count: int
    runtime_event_types: tuple[str, ...]
    provenance_chain_ids: tuple[str, ...]
    version_history_states: tuple[str, ...]
    latest_version_id: str | None
    replay_order: tuple[str, ...]
    provenance_chain_valid: bool
    state_reconstruction_valid: bool


class EvaluationHarness:
    def blueprint(self) -> EvaluationBlueprint:
        benchmark_layers = (
            BenchmarkLayer(
                name="offline rubric evaluation",
                scope="offline",
                primary_metrics=(
                    "target clarification convergence",
                    "baseline placement accuracy",
                    "curriculum quality",
                ),
            ),
            BenchmarkLayer(
                name="interactive tutoring evaluation",
                scope="online",
                primary_metrics=(
                    "target clarification convergence",
                    "checkpoint effectiveness",
                    "review retention",
                ),
            ),
            BenchmarkLayer(
                name="workflow evaluation",
                scope="online",
                primary_metrics=(
                    "curriculum quality",
                    "checkpoint effectiveness",
                    "memory usefulness",
                ),
            ),
            BenchmarkLayer(
                name="traceability evaluation",
                scope="offline",
                primary_metrics=(
                    "source traceability",
                    "detach correctness",
                    "replayability",
                ),
            ),
            BenchmarkLayer(
                name="longitudinal learning evaluation",
                scope="online",
                primary_metrics=(
                    "review retention",
                    "memory usefulness",
                    "adaptation under live usage",
                ),
            ),
        )

        trace_replay = TraceReplayContract(
            requires_structured_traces=True,
            requires_provenance_chain=True,
            requires_version_history=True,
            requires_state_reconstruction=True,
            replay_order=(
                "structured traces",
                "provenance chain",
                "version history",
                "state reconstruction",
            ),
        )

        return EvaluationBlueprint(
            benchmark_layers=benchmark_layers,
            core_metrics=(
                "target clarification convergence",
                "baseline placement accuracy",
                "curriculum quality",
                "checkpoint effectiveness",
                "review retention",
                "memory usefulness",
                "source traceability",
                "safety",
            ),
            offline_responsibilities=(
                "target clarification",
                "baseline placement",
                "curriculum quality",
                "checkpoint effectiveness",
                "source traceability",
            ),
            online_responsibilities=(
                "review retention",
                "memory usefulness",
                "adaptation under live usage",
            ),
            trace_replay=trace_replay,
            source_traceability_checks=(
                "citation coverage",
                "detach correctness",
                "recompute correctness",
            ),
            memory_utility_checks=(
                "validated promotion",
                "noise suppression",
                "scope isolation",
            ),
            checkpoint_effectiveness_checks=(
                "mastery detection",
                "false pass rate",
                "false fail rate",
            ),
        )

    def replay(
        self,
        *,
        runtime_jsonl: Sequence[str] = (),
        provenance_records: Sequence[Mapping[str, object]] = (),
        version_history: Sequence[Mapping[str, object]] = (),
    ) -> TraceReplaySnapshot:
        runtime_events = tuple(self._parse_runtime_event(line) for line in runtime_jsonl)
        event_types = tuple(self._event_type(event) for event in runtime_events)
        provenance_chain_ids = self._provenance_chain_ids(provenance_records)
        version_history_states = self._version_history_states(version_history)
        latest_version_id = self._latest_version_id(version_history)
        provenance_chain_valid = self._provenance_chain_valid(provenance_records)
        state_reconstruction_valid = self._state_reconstruction_valid(version_history_states, latest_version_id)
        if not provenance_chain_valid:
            raise ValueError("provenance chain is incomplete")
        if not state_reconstruction_valid:
            raise ValueError("version history cannot be reconstructed")
        return TraceReplaySnapshot(
            runtime_event_count=len(runtime_events),
            provenance_record_count=len(tuple(provenance_records)),
            version_history_count=len(tuple(version_history)),
            runtime_event_types=event_types,
            provenance_chain_ids=provenance_chain_ids,
            version_history_states=version_history_states,
            latest_version_id=latest_version_id,
            replay_order=self.blueprint().trace_replay.replay_order,
            provenance_chain_valid=provenance_chain_valid,
            state_reconstruction_valid=state_reconstruction_valid,
        )

    @staticmethod
    def _parse_runtime_event(line: str) -> Mapping[str, object]:
        parsed = json.loads(line)
        if not isinstance(parsed, dict):
            raise ValueError("runtime JSONL must contain JSON objects")
        return parsed

    @staticmethod
    def _event_type(event: Mapping[str, object]) -> str:
        for key in ("event_type", "type", "kind"):
            value = event.get(key)
            if isinstance(value, str) and value:
                return value
        return "unknown"

    @staticmethod
    def _latest_version_id(version_history: Sequence[Mapping[str, object]]) -> str | None:
        for entry in reversed(version_history):
            value = entry.get("version_id") or entry.get("id")
            if isinstance(value, str) and value:
                return value
        return None

    @staticmethod
    def _provenance_chain_ids(provenance_records: Sequence[Mapping[str, object]]) -> tuple[str, ...]:
        ids: list[str] = []
        for record in provenance_records:
            contribution_id = record.get("contribution_id")
            if not isinstance(contribution_id, str) or not contribution_id:
                raise ValueError("provenance records must include contribution_id")
            ids.append(contribution_id)
        return tuple(ids)

    @staticmethod
    def _version_history_states(version_history: Sequence[Mapping[str, object]]) -> tuple[str, ...]:
        states: list[str] = []
        for entry in version_history:
            version_id = entry.get("version_id") or entry.get("id")
            if not isinstance(version_id, str) or not version_id:
                raise ValueError("version history entries must include version_id")
            state = entry.get("status")
            if not isinstance(state, str) or not state:
                raise ValueError("version history entries must include status")
            states.append(state)
        return tuple(states)

    @staticmethod
    def _provenance_chain_valid(provenance_records: Sequence[Mapping[str, object]]) -> bool:
        if not provenance_records:
            return False

        if len(provenance_records) == 1:
            return True

        return any(
            isinstance(record.get("supersedes_contribution_id"), str) and record["supersedes_contribution_id"]
            or isinstance(record.get("parent_ids"), (list, tuple)) and len(record["parent_ids"]) > 0
            for record in provenance_records
        )

    @staticmethod
    def _state_reconstruction_valid(version_history_states: tuple[str, ...], latest_version_id: str | None) -> bool:
        return bool(version_history_states) and latest_version_id is not None

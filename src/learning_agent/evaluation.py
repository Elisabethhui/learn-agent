from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class BenchmarkLayer:
    name: str
    scope: str
    primary_metrics: tuple[str, ...]
    scenario_ids: tuple[str, ...]
    sampling_rule: str
    acceptance_criteria: tuple[str, ...]


@dataclass(frozen=True)
class BenchmarkDimensionSpec:
    name: str
    acceptance_criteria: tuple[str, ...]
    minimum_score: float
    scenario_ids: tuple[str, ...]


@dataclass(frozen=True)
class ReleaseGatePolicy:
    release_threshold: float
    regression_threshold: float
    dimension_floors: Mapping[str, float]
    hard_fail_dimensions: tuple[str, ...]

    def overall_score(self, scores: Mapping[str, float]) -> float:
        values = [scores[dimension] for dimension in self.dimension_floors]
        if not values:
            raise ValueError("release gate requires at least one scored dimension")
        return sum(values) / len(values)

    def can_release(self, scores: Mapping[str, float]) -> bool:
        if any(dimension not in scores for dimension in self.dimension_floors):
            return False

        for dimension, floor in self.dimension_floors.items():
            if scores[dimension] < floor:
                return False

        if any(scores[dimension] < 1.0 for dimension in self.hard_fail_dimensions):
            return False

        return self.overall_score(scores) >= self.release_threshold

    def is_regression(self, previous_scores: Mapping[str, float], current_scores: Mapping[str, float]) -> bool:
        if any(dimension not in previous_scores or dimension not in current_scores for dimension in self.dimension_floors):
            raise KeyError("regression comparison requires all scored dimensions")

        previous = self.overall_score(previous_scores)
        current = self.overall_score(current_scores)
        if previous - current >= self.regression_threshold:
            return True

        for dimension, floor in self.dimension_floors.items():
            if current_scores[dimension] < floor:
                return True
            if previous_scores[dimension] - current_scores[dimension] >= self.regression_threshold:
                return True

        return False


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
    benchmark_dimensions: tuple[BenchmarkDimensionSpec, ...]
    core_metrics: tuple[str, ...]
    guardrail_metrics: tuple[str, ...]
    offline_responsibilities: tuple[str, ...]
    online_responsibilities: tuple[str, ...]
    trace_replay: TraceReplayContract
    source_traceability_checks: tuple[str, ...]
    memory_utility_checks: tuple[str, ...]
    checkpoint_effectiveness_checks: tuple[str, ...]
    release_gate: ReleaseGatePolicy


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
                scenario_ids=(
                    "clarification-vague-target",
                    "baseline-diagnostic-vector",
                    "curriculum-ordering",
                ),
                sampling_rule="run the full fixed corpus on every release candidate and every schema change",
                acceptance_criteria=(
                    "target intent converges by round five",
                    "baseline placement matches the diagnostic vector",
                    "curriculum stays prerequisite-first and actionable",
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
                scenario_ids=(
                    "checkpoint-false-pass",
                    "checkpoint-false-fail",
                    "review-delayed-probe",
                ),
                sampling_rule="run the full corpus on release candidates; use a half-sample for routine regression runs",
                acceptance_criteria=(
                    "checkpointing separates mastery from non-mastery",
                    "review probes stay lightweight and delayed",
                    "feedback changes later recall or transfer",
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
                scenario_ids=(
                    "curriculum-end-to-end",
                    "memory-noise-rejection",
                ),
                sampling_rule="run the full corpus on release candidates; sample by changed workflow surface during routine regression",
                acceptance_criteria=(
                    "end-to-end flow reaches the right stage",
                    "memory improves later personalization without pollution",
                ),
            ),
            BenchmarkLayer(
                name="traceability evaluation",
                scope="offline",
                primary_metrics=(
                    "source traceability",
                    "detach / rollback correctness",
                    "replayability",
                ),
                scenario_ids=(
                    "source-lineage-audit",
                    "detach-rollback-cycle",
                ),
                sampling_rule="always run the full corpus when provenance, version history, or storage semantics change",
                acceptance_criteria=(
                    "every canonical output preserves source lineage",
                    "detach removes active influence without losing provenance",
                    "rollback and restore preserve history",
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
                scenario_ids=(
                    "review-transfer-retention",
                    "memory-useful-promotion",
                    "target-change-adaptation",
                ),
                sampling_rule="run the full corpus on release candidates and a staged sample on scheduled regressions",
                acceptance_criteria=(
                    "delayed probes hold signal",
                    "adaptation after target change retains relevant history",
                    "memory remains useful over time",
                ),
            ),
        )

        benchmark_dimensions = (
            BenchmarkDimensionSpec(
                name="target clarification convergence",
                acceptance_criteria=(
                    "clarification converges by round five",
                    "the final target is stable and actionable",
                ),
                minimum_score=0.80,
                scenario_ids=("clarification-vague-target",),
            ),
            BenchmarkDimensionSpec(
                name="baseline placement accuracy",
                acceptance_criteria=(
                    "the diagnostic vector matches the learner's starting level",
                    "placement reflects prerequisites, misconceptions, and readiness",
                ),
                minimum_score=0.80,
                scenario_ids=("baseline-diagnostic-vector",),
            ),
            BenchmarkDimensionSpec(
                name="curriculum quality",
                acceptance_criteria=(
                    "the plan is prerequisite-first and minimally sufficient",
                    "units align to the target without unnecessary repetition",
                ),
                minimum_score=0.85,
                scenario_ids=("curriculum-ordering", "curriculum-end-to-end"),
            ),
            BenchmarkDimensionSpec(
                name="checkpoint effectiveness",
                acceptance_criteria=(
                    "mastery and non-mastery separate cleanly",
                    "remediation triggers before rollback on failure",
                ),
                minimum_score=0.80,
                scenario_ids=("checkpoint-false-pass", "checkpoint-false-fail"),
            ),
            BenchmarkDimensionSpec(
                name="review retention",
                acceptance_criteria=(
                    "delayed probes remain lightweight",
                    "later recall or transfer improves after review",
                ),
                minimum_score=0.75,
                scenario_ids=("review-delayed-probe", "review-transfer-retention"),
            ),
            BenchmarkDimensionSpec(
                name="memory usefulness",
                acceptance_criteria=(
                    "useful memory improves later tutoring or planning",
                    "noise is suppressed and scope is preserved",
                ),
                minimum_score=0.70,
                scenario_ids=("memory-noise-rejection", "memory-useful-promotion"),
            ),
            BenchmarkDimensionSpec(
                name="source traceability",
                acceptance_criteria=(
                    "every canonical output keeps source lineage intact",
                    "missing provenance is treated as a failure in canonical paths",
                ),
                minimum_score=1.00,
                scenario_ids=("source-lineage-audit",),
            ),
            BenchmarkDimensionSpec(
                name="detach / rollback correctness",
                acceptance_criteria=(
                    "detach removes active influence without losing provenance",
                    "rollback, restore, and recompute preserve history",
                ),
                minimum_score=1.00,
                scenario_ids=("detach-rollback-cycle",),
            ),
        )

        release_gate = ReleaseGatePolicy(
            release_threshold=0.85,
            regression_threshold=0.05,
            dimension_floors={dimension.name: dimension.minimum_score for dimension in benchmark_dimensions},
            hard_fail_dimensions=("source traceability", "detach / rollback correctness"),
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
            benchmark_dimensions=benchmark_dimensions,
            core_metrics=(
                "target clarification convergence",
                "baseline placement accuracy",
                "curriculum quality",
                "checkpoint effectiveness",
                "review retention",
                "memory usefulness",
                "source traceability",
                "detach / rollback correctness",
            ),
            guardrail_metrics=("safety",),
            release_gate=release_gate,
            offline_responsibilities=(
                "target clarification",
                "baseline placement",
                "curriculum quality",
                "source traceability",
            ),
            online_responsibilities=(
                "checkpoint effectiveness",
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

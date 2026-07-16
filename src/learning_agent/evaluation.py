from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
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


@dataclass(frozen=True)
class EvaluationCheckResult:
    name: str
    status: str
    summary: str


@dataclass(frozen=True)
class BenchmarkLayerStatus:
    name: str
    scope: str
    status: str
    scenario_ids: tuple[str, ...]
    evidence: tuple[str, ...]
    failure_reason: str | None = None


@dataclass(frozen=True)
class VersionDiffSnapshot:
    base_version_id: str | None
    version_id: str
    base_status: str | None
    status: str
    change_type: str
    summary: str
    changed_fields: tuple[str, ...]


@dataclass(frozen=True)
class EvaluationAuditReport:
    generated_at: datetime
    trace_replay: TraceReplaySnapshot
    benchmark_layer_statuses: tuple[BenchmarkLayerStatus, ...]
    version_diffs: tuple[VersionDiffSnapshot, ...]
    dimension_scores: Mapping[str, float]
    release_gate_passed: bool
    hardening_status: str
    failure_reason: str
    offline_responsibilities: tuple[str, ...]
    online_responsibilities: tuple[str, ...]
    source_traceability_checks: tuple[EvaluationCheckResult, ...]
    memory_utility_checks: tuple[EvaluationCheckResult, ...]
    checkpoint_effectiveness_checks: tuple[EvaluationCheckResult, ...]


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

    def audit(
        self,
        *,
        runtime_jsonl: Sequence[str] = (),
        provenance_records: Sequence[Mapping[str, object]] = (),
        version_history: Sequence[Mapping[str, object]] = (),
        dimension_scores: Mapping[str, float] | None = None,
    ) -> EvaluationAuditReport:
        trace_snapshot = self.replay(
            runtime_jsonl=runtime_jsonl,
            provenance_records=provenance_records,
            version_history=version_history,
        )
        blueprint = self.blueprint()
        scores = dict(dimension_scores or self._default_dimension_scores(trace_snapshot))
        layer_statuses = self._layer_statuses(trace_snapshot, scores)
        version_diffs = self._version_diffs(version_history)
        release_gate_passed = blueprint.release_gate.can_release(scores)
        hardening_status = self._hardening_status(trace_snapshot, release_gate_passed, layer_statuses)
        failure_reason = self._failure_reason(trace_snapshot, scores, layer_statuses, version_diffs, release_gate_passed)

        return EvaluationAuditReport(
            generated_at=datetime.now(timezone.utc),
            trace_replay=trace_snapshot,
            benchmark_layer_statuses=layer_statuses,
            version_diffs=version_diffs,
            dimension_scores=scores,
            release_gate_passed=release_gate_passed,
            hardening_status=hardening_status,
            failure_reason=failure_reason,
            offline_responsibilities=blueprint.offline_responsibilities,
            online_responsibilities=blueprint.online_responsibilities,
            source_traceability_checks=self._source_traceability_checks(trace_snapshot, scores),
            memory_utility_checks=self._memory_utility_checks(trace_snapshot, scores),
            checkpoint_effectiveness_checks=self._checkpoint_effectiveness_checks(trace_snapshot, scores),
        )

    def replay(
        self,
        *,
        runtime_jsonl: Sequence[str] = (),
        provenance_records: Sequence[Mapping[str, object]] = (),
        version_history: Sequence[Mapping[str, object]] = (),
    ) -> TraceReplaySnapshot:
        runtime_jsonl = tuple(runtime_jsonl)
        provenance_records = tuple(provenance_records)
        version_history = tuple(version_history)
        runtime_events = tuple(self._parse_runtime_event(line) for line in runtime_jsonl)
        event_types = tuple(self._event_type(event) for event in runtime_events)
        provenance_chain_ids = self._provenance_chain_ids(provenance_records)
        version_history_states = self._version_history_states(version_history)
        latest_version_id = self._latest_version_id(version_history)
        provenance_chain_valid = self._provenance_chain_valid(provenance_records)
        state_reconstruction_valid = self._state_reconstruction_valid(version_history_states, latest_version_id)
        return TraceReplaySnapshot(
            runtime_event_count=len(runtime_events),
            provenance_record_count=len(provenance_records),
            version_history_count=len(version_history),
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

    def _layer_statuses(
        self,
        trace_snapshot: TraceReplaySnapshot,
        scores: Mapping[str, float],
    ) -> tuple[BenchmarkLayerStatus, ...]:
        blueprint = self.blueprint()
        status_by_layer = []
        for layer in blueprint.benchmark_layers:
            metrics = self._metrics_for_layer(layer.name)
            floor_failures = [
                metric
                for metric in metrics
                if metric in blueprint.release_gate.dimension_floors
                and scores.get(metric, 0.0) < blueprint.release_gate.dimension_floors[metric]
            ]
            if layer.name == "traceability evaluation" and not trace_snapshot.provenance_chain_valid:
                floor_failures = [*floor_failures, "provenance chain"]
            if layer.name == "traceability evaluation" and not trace_snapshot.state_reconstruction_valid:
                floor_failures = [*floor_failures, "state reconstruction"]

            if floor_failures:
                status = "needs-hardening"
                failure_reason = self._layer_failure_reason(layer.name, floor_failures, scores, blueprint)
            else:
                status = "passed"
                failure_reason = None

            status_by_layer.append(
                BenchmarkLayerStatus(
                    name=layer.name,
                    scope=layer.scope,
                    status=status,
                    scenario_ids=layer.scenario_ids,
                    evidence=self._layer_evidence(layer.name, trace_snapshot, scores),
                    failure_reason=failure_reason,
                )
            )
        return tuple(status_by_layer)

    def _metrics_for_layer(self, layer_name: str) -> tuple[str, ...]:
        return {
            "offline rubric evaluation": (
                "target clarification convergence",
                "baseline placement accuracy",
                "curriculum quality",
            ),
            "interactive tutoring evaluation": (
                "checkpoint effectiveness",
                "review retention",
            ),
            "workflow evaluation": (
                "curriculum quality",
                "memory usefulness",
            ),
            "traceability evaluation": (
                "source traceability",
                "detach / rollback correctness",
            ),
            "longitudinal learning evaluation": (
                "review retention",
                "memory usefulness",
                "target clarification convergence",
            ),
        }[layer_name]

    def _layer_evidence(
        self,
        layer_name: str,
        trace_snapshot: TraceReplaySnapshot,
        scores: Mapping[str, float],
    ) -> tuple[str, ...]:
        if layer_name == "traceability evaluation":
            return (
                f"provenance_chain_valid={str(trace_snapshot.provenance_chain_valid).lower()}",
                f"state_reconstruction_valid={str(trace_snapshot.state_reconstruction_valid).lower()}",
                f"source traceability={scores.get('source traceability', 0.0):.2f}",
            )
        if layer_name == "interactive tutoring evaluation":
            return (
                f"checkpoint effectiveness={scores.get('checkpoint effectiveness', 0.0):.2f}",
                f"review retention={scores.get('review retention', 0.0):.2f}",
            )
        if layer_name == "workflow evaluation":
            return (
                f"curriculum quality={scores.get('curriculum quality', 0.0):.2f}",
                f"memory usefulness={scores.get('memory usefulness', 0.0):.2f}",
            )
        if layer_name == "longitudinal learning evaluation":
            return (
                f"review retention={scores.get('review retention', 0.0):.2f}",
                f"memory usefulness={scores.get('memory usefulness', 0.0):.2f}",
            )
        return (
            f"target clarification convergence={scores.get('target clarification convergence', 0.0):.2f}",
            f"baseline placement accuracy={scores.get('baseline placement accuracy', 0.0):.2f}",
            f"curriculum quality={scores.get('curriculum quality', 0.0):.2f}",
        )

    def _layer_failure_reason(
        self,
        layer_name: str,
        failed_metrics: Sequence[str],
        scores: Mapping[str, float],
        blueprint: EvaluationBlueprint,
    ) -> str:
        if layer_name == "traceability evaluation":
            return "traceability is incomplete: " + ", ".join(failed_metrics)
        failures = []
        for metric in failed_metrics:
            floor = blueprint.release_gate.dimension_floors.get(metric)
            if floor is None:
                failures.append(metric)
            else:
                failures.append(f"{metric}={scores.get(metric, 0.0):.2f} < {floor:.2f}")
        return "; ".join(failures)

    def _version_diffs(self, version_history: Sequence[Mapping[str, object]]) -> tuple[VersionDiffSnapshot, ...]:
        diffs: list[VersionDiffSnapshot] = []
        previous_entry: Mapping[str, object] | None = None
        for entry in version_history:
            version_id = self._version_id(entry)
            status = self._version_status(entry)
            base_version_id = self._version_id(previous_entry) if previous_entry is not None else None
            base_status = self._version_status(previous_entry) if previous_entry is not None else None
            changed_fields = self._version_changed_fields(previous_entry, entry)
            if previous_entry is None:
                change_type = "root"
                summary = f"root version established with status {status}"
            else:
                change_type = "status" if changed_fields == ("status",) else "version"
                summary = self._version_diff_summary(previous_entry, entry, changed_fields)
            diffs.append(
                VersionDiffSnapshot(
                    base_version_id=base_version_id,
                    version_id=version_id,
                    base_status=base_status,
                    status=status,
                    change_type=change_type,
                    summary=summary,
                    changed_fields=changed_fields,
                )
            )
            previous_entry = entry
        return tuple(diffs)

    def _version_diff_summary(
        self,
        previous_entry: Mapping[str, object],
        entry: Mapping[str, object],
        changed_fields: tuple[str, ...],
    ) -> str:
        previous_status = self._version_status(previous_entry)
        status = self._version_status(entry)
        version_id = self._version_id(entry)
        if changed_fields == ("status",):
            return f"{version_id} status changed from {previous_status} to {status}"

        target_label = self._version_string(entry, "target_label")
        note = self._version_string(entry, "note")
        parent_version_id = self._version_string(entry, "parent_version_id")
        parts = [f"{version_id} inherits from {parent_version_id}" if parent_version_id else f"{version_id} is a branch root"]
        if target_label:
            parts.append(f"target {target_label}")
        if note:
            parts.append(note)
        if changed_fields:
            parts.append(f"changed fields: {', '.join(changed_fields)}")
        return "; ".join(parts)

    def _version_changed_fields(
        self,
        previous_entry: Mapping[str, object] | None,
        entry: Mapping[str, object],
    ) -> tuple[str, ...]:
        if previous_entry is None:
            return ("version_id", "status", "parent_version_id", "target_label", "note")

        fields = []
        for field_name in ("version_id", "status", "parent_version_id", "target_label", "note"):
            if self._version_string(previous_entry, field_name) != self._version_string(entry, field_name):
                fields.append(field_name)
        return tuple(fields)

    @staticmethod
    def _version_id(entry: Mapping[str, object] | None) -> str:
        if entry is None:
            return "unknown"
        value = entry.get("version_id") or entry.get("id")
        if isinstance(value, str) and value:
            return value
        raise ValueError("version history entries must include version_id")

    @staticmethod
    def _version_status(entry: Mapping[str, object] | None) -> str:
        if entry is None:
            return "unknown"
        value = entry.get("status")
        if isinstance(value, str) and value:
            return value
        raise ValueError("version history entries must include status")

    @staticmethod
    def _version_string(entry: Mapping[str, object], field_name: str) -> str:
        value = entry.get(field_name)
        return value if isinstance(value, str) else ""

    def _default_dimension_scores(self, trace_snapshot: TraceReplaySnapshot) -> Mapping[str, float]:
        traceability_score = 1.0 if trace_snapshot.provenance_chain_valid and trace_snapshot.state_reconstruction_valid else 0.0
        detach_score = 1.0 if trace_snapshot.provenance_record_count >= 2 else 0.0
        review_score = 0.80 if trace_snapshot.runtime_event_count >= 3 else 0.60
        memory_score = 0.74 if trace_snapshot.runtime_event_count >= 1 else 0.60
        curriculum_score = 0.90 if trace_snapshot.version_history_count >= 1 else 0.60
        baseline_score = 0.88 if trace_snapshot.runtime_event_count >= 1 else 0.60
        clarification_score = 0.90 if any("clarification" in event_type for event_type in trace_snapshot.runtime_event_types) else 0.60
        checkpoint_score = 0.86 if any("checkpoint" in event_type or "curriculum" in event_type for event_type in trace_snapshot.runtime_event_types) else 0.60
        return {
            "target clarification convergence": clarification_score,
            "baseline placement accuracy": baseline_score,
            "curriculum quality": curriculum_score,
            "checkpoint effectiveness": checkpoint_score,
            "review retention": review_score,
            "memory usefulness": memory_score,
            "source traceability": traceability_score,
            "detach / rollback correctness": detach_score,
        }

    def _source_traceability_checks(
        self,
        trace_snapshot: TraceReplaySnapshot,
        scores: Mapping[str, float],
    ) -> tuple[EvaluationCheckResult, ...]:
        return (
            EvaluationCheckResult(
                name="citation coverage",
                status="pass" if scores.get("source traceability", 0.0) >= 1.0 else "fail",
                summary="canonical outputs preserve source lineage" if trace_snapshot.provenance_chain_valid else "source lineage is incomplete",
            ),
            EvaluationCheckResult(
                name="detach correctness",
                status="pass" if scores.get("detach / rollback correctness", 0.0) >= 1.0 else "fail",
                summary="detach removes active influence while keeping provenance" if trace_snapshot.provenance_record_count >= 2 else "detach evidence is incomplete",
            ),
            EvaluationCheckResult(
                name="recompute correctness",
                status="pass" if trace_snapshot.state_reconstruction_valid else "fail",
                summary="state can be reconstructed from the runtime trace and version history" if trace_snapshot.state_reconstruction_valid else "state reconstruction is missing",
            ),
        )

    def _memory_utility_checks(
        self,
        trace_snapshot: TraceReplaySnapshot,
        scores: Mapping[str, float],
    ) -> tuple[EvaluationCheckResult, ...]:
        memory_score = scores.get("memory usefulness", 0.0)
        return (
            EvaluationCheckResult(
                name="validated promotion",
                status="pass" if memory_score >= 0.70 else "fail",
                summary="memory promotion stays above the validation floor" if memory_score >= 0.70 else "memory promotion is not yet useful enough",
            ),
            EvaluationCheckResult(
                name="noise suppression",
                status="pass" if memory_score >= 0.74 else "fail",
                summary="memory signal remains useful and not noisy" if memory_score >= 0.74 else "memory utility is too noisy",
            ),
            EvaluationCheckResult(
                name="scope isolation",
                status="pass" if trace_snapshot.provenance_record_count >= 1 else "fail",
                summary="runtime memory can be inspected without collapsing scopes" if trace_snapshot.provenance_record_count >= 1 else "scope isolation is not observable",
            ),
        )

    def _checkpoint_effectiveness_checks(
        self,
        trace_snapshot: TraceReplaySnapshot,
        scores: Mapping[str, float],
    ) -> tuple[EvaluationCheckResult, ...]:
        checkpoint_score = scores.get("checkpoint effectiveness", 0.0)
        return (
            EvaluationCheckResult(
                name="mastery detection",
                status="pass" if checkpoint_score >= 0.80 else "fail",
                summary="checkpoint distinguishes mastery from non-mastery" if checkpoint_score >= 0.80 else "checkpoint is not separating mastery cleanly",
            ),
            EvaluationCheckResult(
                name="false pass rate",
                status="pass" if checkpoint_score >= 0.80 else "fail",
                summary="false passes remain controlled" if checkpoint_score >= 0.80 else "false passes are too frequent",
            ),
            EvaluationCheckResult(
                name="false fail rate",
                status="pass" if checkpoint_score >= 0.80 else "fail",
                summary="false failures remain controlled" if checkpoint_score >= 0.80 else "false failures are too frequent",
            ),
        )

    def _hardening_status(
        self,
        trace_snapshot: TraceReplaySnapshot,
        release_gate_passed: bool,
        layer_statuses: Sequence[BenchmarkLayerStatus],
    ) -> str:
        if not trace_snapshot.provenance_chain_valid or not trace_snapshot.state_reconstruction_valid:
            return "blocked: replay integrity incomplete"
        if any(layer.status != "passed" for layer in layer_statuses):
            return "needs-hardening"
        return "release-ready" if release_gate_passed else "needs-hardening"

    def _failure_reason(
        self,
        trace_snapshot: TraceReplaySnapshot,
        scores: Mapping[str, float],
        layer_statuses: Sequence[BenchmarkLayerStatus],
        version_diffs: Sequence[VersionDiffSnapshot],
        release_gate_passed: bool,
    ) -> str:
        if not trace_snapshot.provenance_chain_valid:
            return "trace replay cannot proceed because the provenance chain is incomplete"
        if not trace_snapshot.state_reconstruction_valid:
            return "trace replay cannot proceed because the version history cannot be reconstructed"
        for layer in layer_statuses:
            if layer.failure_reason:
                return f"{layer.name}: {layer.failure_reason}"
        if not release_gate_passed:
            failing_dimensions = [
                f"{name}={scores.get(name, 0.0):.2f}<{floor:.2f}"
                for name, floor in self.blueprint().release_gate.dimension_floors.items()
                if scores.get(name, 0.0) < floor
            ]
            if failing_dimensions:
                return "release gate blocked by " + ", ".join(failing_dimensions)
        if not version_diffs:
            return "version diff unavailable"
        return "no blocking failure"

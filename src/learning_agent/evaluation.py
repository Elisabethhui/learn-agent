from __future__ import annotations

from dataclasses import dataclass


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

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from html import escape
from typing import Mapping, Sequence

from wsgiref.simple_server import make_server

from .curriculum import CurriculumOrchestrator, CurriculumExecutionSnapshot
from .evaluation import EvaluationAuditReport, EvaluationHarness
from .target_flow import TargetFlowSnapshot, build_demo_target_flow_snapshot


@dataclass(frozen=True)
class AdapterBoundary:
    name: str
    read_methods: tuple[str, ...]
    write_methods: tuple[str, ...]
    guarantees: tuple[str, ...]


@dataclass(frozen=True)
class CurrentTargetState:
    target_id: str
    label: str
    status: str
    confidence: float
    source: str
    updated_at: datetime
    provenance_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class TargetRevisionRecordState:
    revision_id: str
    mode: str
    state: str
    from_target_id: str
    from_label: str
    to_target_id: str
    to_label: str
    rationale: str
    created_at: datetime


@dataclass(frozen=True)
class TargetRevisionState:
    revision_mode: str
    incoming_target: CurrentTargetState
    revision_history: tuple[TargetRevisionRecordState, ...]
    revision_chain_note: str


@dataclass(frozen=True)
class BaselineState:
    baseline_id: str
    status: str
    placement_stage: str
    rubric_summary: tuple[str, ...]
    diagnostic_notes: tuple[str, ...]
    updated_at: datetime


@dataclass(frozen=True)
class CurriculumVersionState:
    version_id: str
    status: str
    revision_mode: str | None
    parent_version_id: str | None
    target_label: str
    note: str


@dataclass(frozen=True)
class CurriculumState:
    curriculum_id: str
    lifecycle_state: str
    version: str
    entry_stage: str
    current_stage: str
    next_action: str
    checkpoint_state: str
    review_state: str
    version_chain: tuple[CurriculumVersionState, ...]
    execution: CurriculumExecutionSnapshot
    updated_at: datetime


@dataclass(frozen=True)
class MemoryEntryState:
    memory_id: str
    storage_tier: str
    stability: str
    visibility: str
    status: str
    bucket: str
    content: str
    scope: str
    provenance_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class MemoryState:
    short_term_summary: tuple[str, ...]
    long_term_summary: tuple[str, ...]
    entries: tuple[MemoryEntryState, ...]
    validation_state: str
    visibility_state: str
    retention_note: str
    updated_at: datetime


@dataclass(frozen=True)
class ProvenanceState:
    source_material_count: int
    contribution_count: int
    attached_count: int
    detached_count: int
    recompute_pending_count: int
    latest_operation: str
    updated_at: datetime
    source_materials: tuple["SourceMaterialState", ...] = ()
    contribution_records: tuple["ContributionRecordState", ...] = ()
    graph_nodes: tuple["ContributionGraphNodeState", ...] = ()


@dataclass(frozen=True)
class EvaluationState:
    audit_report: EvaluationAuditReport


@dataclass(frozen=True)
class SourceMaterialState:
    source_material_id: str
    source_type: str
    ingest_status: str
    origin_uri: str
    raw_location: str
    authorization_scope: tuple[str, ...]
    source_chain: tuple[str, ...]


@dataclass(frozen=True)
class ContributionRecordState:
    contribution_id: str
    source_material_id: str
    plugin_id: str
    plugin_version: str
    version: int
    confidence: float
    detach_state: str
    transformation_lineage: tuple[str, ...]
    derived_entry_ids: tuple[str, ...]
    supersedes_contribution_id: str | None


@dataclass(frozen=True)
class ContributionGraphNodeState:
    node_id: str
    parent_ids: tuple[str, ...]
    child_ids: tuple[str, ...]
    status: str
    recompute_flag: bool


@dataclass(frozen=True)
class RuntimeEvent:
    event_id: str
    occurred_at: datetime
    event_type: str
    severity: str
    actor: str
    title: str
    summary: str
    conversation_id: str | None = None
    session_id: str | None = None
    message_refs: tuple[str, ...] = ()
    provenance_refs: tuple[str, ...] = ()
    state_refs: tuple[str, ...] = ()
    payload: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class RuntimeEventLog:
    entries: tuple[RuntimeEvent, ...] = ()

    def append(self, event: RuntimeEvent) -> "RuntimeEventLog":
        return replace(self, entries=self.entries + (event,))

    def latest(self) -> RuntimeEvent | None:
        return self.entries[-1] if self.entries else None


@dataclass(frozen=True)
class LearningRuntimeState:
    target_flow: TargetFlowSnapshot
    current_target: CurrentTargetState
    target_revision: TargetRevisionState
    baseline: BaselineState
    curriculum: CurriculumState
    memory: MemoryState
    provenance: ProvenanceState
    evaluation: EvaluationState
    event_log: RuntimeEventLog
    adapter_boundary: AdapterBoundary


class LearningAgentAdapter(ABC):
    @abstractmethod
    def load_runtime_state(self) -> LearningRuntimeState:
        raise NotImplementedError

    @abstractmethod
    def append_event(self, event: RuntimeEvent) -> None:
        raise NotImplementedError


class InMemoryLearningAgentAdapter(LearningAgentAdapter):
    def __init__(self, initial_state: LearningRuntimeState):
        self._state = initial_state

    def load_runtime_state(self) -> LearningRuntimeState:
        return self._state

    def append_event(self, event: RuntimeEvent) -> None:
        self._state = replace(self._state, event_log=self._state.event_log.append(event))


def build_mock_runtime_state(
    *,
    now: datetime | None = None,
) -> LearningRuntimeState:
    timestamp = now or datetime(2026, 7, 16, 9, 30, tzinfo=timezone.utc)
    target_flow = build_demo_target_flow_snapshot()
    curriculum_orchestrator = CurriculumOrchestrator()
    curriculum_plan = curriculum_orchestrator.build_plan(
        target_id=target_flow.request.target_id,
        baseline=target_flow.baseline_vector,
        source_material_available=True,
    )
    curriculum_execution = curriculum_orchestrator.build_execution_snapshot(
        curriculum_plan,
        current_stage=curriculum_plan.entry_stage,
    )
    current_target_label = target_flow.recommended_target.label if target_flow.recommended_target else target_flow.resolved_target
    current_target = CurrentTargetState(
        target_id=target_flow.request.target_id,
        label=current_target_label,
        status="stable",
        confidence=target_flow.recommended_target.confidence if target_flow.recommended_target else 0.72,
        source="candidate fallback recommendation",
        updated_at=timestamp,
        provenance_refs=("issue:02-target-clarification", f"target:{target_flow.request.target_id}"),
    )
    incoming_target = CurrentTargetState(
        target_id="target-revision-002",
        label="Learn backend systems",
        status="incoming",
        confidence=0.63,
        source="user revision proposal",
        updated_at=timestamp,
        provenance_refs=("issue:05-target-revision-and-curriculum-versioning", "target:target-revision-002"),
    )
    target_revision = TargetRevisionState(
        revision_mode="branch",
        incoming_target=incoming_target,
        revision_history=(
            TargetRevisionRecordState(
                revision_id="target-revision-001",
                mode="refine",
                state="current",
                from_target_id="target-clarified-001",
                from_label="Learn AI",
                to_target_id=current_target.target_id,
                to_label=current_target.label,
                rationale="tightened the vague goal into an executable target",
                created_at=timestamp,
            ),
            TargetRevisionRecordState(
                revision_id="target-revision-002",
                mode="branch",
                state="incoming",
                from_target_id=current_target.target_id,
                from_label=current_target.label,
                to_target_id=incoming_target.target_id,
                to_label=incoming_target.label,
                rationale="preserve the current line while opening a new branch",
                created_at=timestamp,
            ),
        ),
        revision_chain_note="The incoming target is carried as a read-only proposal while the current target remains active.",
    )
    version_chain = (
        CurriculumVersionState(
            version_id="curriculum-001-v3",
            status="active",
            revision_mode="branch",
            parent_version_id="curriculum-001-v2",
            target_label=incoming_target.label,
            note="active branch version",
        ),
        CurriculumVersionState(
            version_id="curriculum-001-v2",
            status="superseded",
            revision_mode="refine",
            parent_version_id="curriculum-001-v1",
            target_label=current_target.label,
            note="previous version retained in history",
        ),
        CurriculumVersionState(
            version_id="curriculum-001-v1",
            status="branched",
            revision_mode=None,
            parent_version_id=None,
            target_label="Learn AI",
            note="root curriculum version",
        ),
    )
    adapter_boundary = AdapterBoundary(
        name="learning-agent runtime shell",
        read_methods=("load_runtime_state()",),
        write_methods=("append_event(event)",),
        guarantees=(
            "state is read-only to the UI",
            "mock and real providers must share the same snapshot schema",
            "clarification and baseline logic stay behind the service boundary",
        ),
    )

    events = RuntimeEventLog(
        entries=(
            RuntimeEvent(
                event_id="evt-0001",
                occurred_at=timestamp,
                event_type="clarification.rounds.recorded",
                severity="info",
                actor="system",
                title="Clarification rounds recorded",
                summary="The shell is showing the clarification conversation without running clarification logic in the UI.",
                provenance_refs=("target:clarification-001",),
                state_refs=("clarification-001",),
                payload={"surface": "clarification conversation"},
            ),
            RuntimeEvent(
                event_id="evt-0002",
                occurred_at=timestamp,
                event_type="clarification.recommended",
                severity="info",
                actor="system",
                title="Recommended target selected",
                summary="The repeated ambiguity produced candidate targets and a recommendation before baseline started.",
                provenance_refs=("target:recommendation-001",),
                state_refs=("target-clarified-001",),
                payload={"surface": "candidate targets"},
            ),
            RuntimeEvent(
                event_id="evt-0003",
                occurred_at=timestamp,
                event_type="target.converged",
                severity="info",
                actor="system",
                title="Target converged",
                summary="The recommendation has become the resolved target so the curriculum can proceed later.",
                provenance_refs=("target:target-clarified-001",),
                state_refs=("target-clarified-001",),
                payload={"surface": "target convergence"},
            ),
            RuntimeEvent(
                event_id="evt-0004",
                occurred_at=timestamp,
                event_type="baseline.vector.built",
                severity="info",
                actor="system",
                title="Baseline vector built",
                summary="The baseline stays diagnostic and separate from a single-score summary.",
                provenance_refs=("baseline:baseline-clarified-001",),
                state_refs=("baseline-clarified-001",),
                payload={"surface": "baseline vector"},
            ),
            RuntimeEvent(
                event_id="evt-0005",
                occurred_at=timestamp,
                event_type="curriculum.shell.initialized",
                severity="info",
                actor="system",
                title="Curriculum shell initialized",
                summary="The curriculum remains a downstream shell and does not own clarification or baseline logic.",
                provenance_refs=("curriculum:curriculum-001",),
                state_refs=("curriculum-001",),
                payload={"surface": "curriculum state"},
            ),
        )
    )

    source_materials = (
        SourceMaterialState(
            source_material_id="src-001",
            source_type="pdf",
            ingest_status="ingested",
            origin_uri="file:///documents/notes.pdf",
            raw_location="/vault/07-sources/raw/src-001/sha256-acde1234.pdf",
            authorization_scope=("retain", "transform"),
            source_chain=("file:///documents/notes.pdf", "raw payload", "contrib-001", "contrib-002"),
        ),
        SourceMaterialState(
            source_material_id="src-002",
            source_type="url",
            ingest_status="indexed",
            origin_uri="https://example.com/lesson",
            raw_location="/vault/07-sources/raw/src-002/sha256-bcde5678.html",
            authorization_scope=("retain", "recompute"),
            source_chain=("https://example.com/lesson", "raw payload", "contrib-003"),
        ),
    )
    contribution_records = (
        ContributionRecordState(
            contribution_id="contrib-001",
            source_material_id="src-001",
            plugin_id="web-fetch",
            plugin_version="1.0.0",
            version=1,
            confidence=0.92,
            detach_state="attached",
            transformation_lineage=("fetch", "normalize"),
            derived_entry_ids=("draft-1",),
            supersedes_contribution_id=None,
        ),
        ContributionRecordState(
            contribution_id="contrib-002",
            source_material_id="src-001",
            plugin_id="draft-assembly",
            plugin_version="1.0.0",
            version=2,
            confidence=0.88,
            detach_state="detached",
            transformation_lineage=("fetch", "normalize", "draft"),
            derived_entry_ids=("draft-2",),
            supersedes_contribution_id="contrib-001:v1",
        ),
        ContributionRecordState(
            contribution_id="contrib-003",
            source_material_id="src-002",
            plugin_id="web-fetch",
            plugin_version="1.1.0",
            version=1,
            confidence=0.79,
            detach_state="recompute_pending",
            transformation_lineage=("fetch", "extract", "draft"),
            derived_entry_ids=("draft-3",),
            supersedes_contribution_id=None,
        ),
    )
    graph_nodes = (
        ContributionGraphNodeState(
            node_id="contrib-001",
            parent_ids=(),
            child_ids=("contrib-002",),
            status="attached",
            recompute_flag=False,
        ),
        ContributionGraphNodeState(
            node_id="contrib-002",
            parent_ids=("contrib-001",),
            child_ids=(),
            status="detached",
            recompute_flag=True,
        ),
        ContributionGraphNodeState(
            node_id="contrib-003",
            parent_ids=(),
            child_ids=(),
            status="recompute_pending",
            recompute_flag=True,
        ),
    )
    evaluation_harness = EvaluationHarness()
    runtime_jsonl = tuple(
        json.dumps(
            {
                "event_type": event.event_type,
                "event_id": event.event_id,
                "severity": event.severity,
            }
        )
        for event in events.entries
    )
    version_history = (
        {
            "version_id": "curriculum-001-v1",
            "status": "branched",
            "parent_version_id": None,
            "target_label": "Learn AI",
            "note": "root curriculum version",
        },
        {
            "version_id": "curriculum-001-v2",
            "status": "superseded",
            "parent_version_id": "curriculum-001-v1",
            "target_label": current_target.label,
            "note": "previous version retained in history",
        },
        {
            "version_id": "curriculum-001-v3",
            "status": "active",
            "parent_version_id": "curriculum-001-v2",
            "target_label": incoming_target.label,
            "note": "active branch version",
        },
    )
    provenance_records = tuple(
        {
            "contribution_id": record.contribution_id,
            "source_material_id": record.source_material_id,
            "plugin_id": record.plugin_id,
            "plugin_version": record.plugin_version,
            "version": record.version,
            "detach_state": record.detach_state,
            "transformation_lineage": record.transformation_lineage,
            "derived_entry_ids": record.derived_entry_ids,
            "supersedes_contribution_id": record.supersedes_contribution_id,
        }
        for record in contribution_records
    )
    evaluation_report = evaluation_harness.audit(
        runtime_jsonl=runtime_jsonl,
        provenance_records=provenance_records,
        version_history=version_history,
        dimension_scores={
            "target clarification convergence": 0.90,
            "baseline placement accuracy": 0.88,
            "curriculum quality": 0.91,
            "checkpoint effectiveness": 0.86,
            "review retention": 0.80,
            "memory usefulness": 0.74,
            "source traceability": 1.00,
            "detach / rollback correctness": 1.00,
        },
    )
    return LearningRuntimeState(
        target_flow=target_flow,
        current_target=current_target,
        target_revision=target_revision,
        baseline=BaselineState(
            baseline_id=target_flow.baseline_vector.baseline_id,
            status="diagnostic",
            placement_stage=target_flow.baseline_vector.curriculum_placement.start_stage,
            rubric_summary=(
                "baseline stays diagnostic rather than collapsing into a single score",
                "curriculum placement is derived from the vector and kept separate",
            ),
            diagnostic_notes=_format_baseline_diagnostics(target_flow.baseline_vector),
            updated_at=timestamp,
        ),
        curriculum=CurriculumState(
            curriculum_id="curriculum-001",
            lifecycle_state="draft",
            version=version_chain[0].version_id,
            entry_stage=curriculum_plan.entry_stage,
            current_stage=curriculum_execution.current_stage,
            next_action="await curriculum orchestrator",
            checkpoint_state=f"{curriculum_execution.current_stage} checkpoint scheduled",
            review_state=curriculum_execution.review_status,
            version_chain=version_chain,
            execution=curriculum_execution,
            updated_at=timestamp,
        ),
        memory=MemoryState(
            short_term_summary=(
                "session-local shell notes",
                "no durable memory promotion in this issue",
            ),
            long_term_summary=(
                "stable long-term memory is gated by validation",
                "superseded and tombstoned entries remain inspectable history",
            ),
            entries=(
                MemoryEntryState(
                    memory_id="memory-001",
                    storage_tier="short-term",
                    stability="transient",
                    visibility="shared",
                    status="active",
                    bucket="transient",
                    content="session-local clarification notes",
                    scope="session",
                    provenance_refs=("clarification:round-5",),
                ),
                MemoryEntryState(
                    memory_id="memory-002",
                    storage_tier="long-term",
                    stability="stable",
                    visibility="shared",
                    status="active",
                    bucket="stable",
                    content="The learner prefers worked examples before abstract summaries.",
                    scope="global",
                    provenance_refs=("memory:promotion-001",),
                ),
                MemoryEntryState(
                    memory_id="memory-003",
                    storage_tier="long-term",
                    stability="stable",
                    visibility="isolated",
                    status="deleted",
                    bucket="tombstone",
                    content="A private preference was deleted after correction.",
                    scope="project-abc",
                    provenance_refs=("memory:delete-001",),
                ),
            ),
            validation_state="unvalidated",
            visibility_state="mixed: short-term visible, long-term gated, tombstones retained for audit",
            retention_note="long-term memory remains gated by validation and explicit isolation",
            updated_at=timestamp,
        ),
        provenance=ProvenanceState(
            source_material_count=len(source_materials),
            contribution_count=3,
            attached_count=1,
            detached_count=1,
            recompute_pending_count=1,
            latest_operation="source ingest and provenance graph snapshot",
            updated_at=timestamp,
            source_materials=source_materials,
            contribution_records=contribution_records,
            graph_nodes=graph_nodes,
        ),
        evaluation=EvaluationState(audit_report=evaluation_report),
        event_log=events,
        adapter_boundary=adapter_boundary,
    )


def render_dashboard_html(state: LearningRuntimeState) -> str:
    target_chip = f"{escape('converged' if state.target_flow.target_converged else 'clarifying')} target"
    clarification_chip = f"{state.target_flow.clarification_result.rounds_used}/{len(state.target_flow.request.clarification_rounds)} rounds"
    curriculum_chip = f"{escape(state.curriculum.lifecycle_state)} curriculum"
    memory_chip = escape(state.memory.validation_state)
    revision_chip = escape(state.target_revision.revision_mode)
    stable_count = sum(entry.bucket == "stable" for entry in state.memory.entries)
    transient_count = sum(entry.bucket == "transient" for entry in state.memory.entries)
    tombstone_count = sum(entry.bucket == "tombstone" for entry in state.memory.entries)
    memory_bucket_chip = f"{stable_count} stable / {transient_count} transient / {tombstone_count} tombstone"
    provenance_chip = f"{state.provenance.attached_count} attached / {state.provenance.detached_count} detached"
    audit_report = state.evaluation.audit_report
    audit_chip = escape(audit_report.hardening_status)

    return f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Learning Agent Shell</title>
    <style>
      :root {{
        color-scheme: dark;
        --bg: #07111f;
        --bg-2: #0d1729;
        --panel: rgba(15, 24, 38, 0.92);
        --panel-soft: rgba(20, 32, 49, 0.9);
        --line: rgba(140, 168, 200, 0.18);
        --line-strong: rgba(140, 168, 200, 0.32);
        --text: #ebf4ff;
        --muted: #9fb3cd;
        --accent: #60d6c9;
        --accent-2: #f2c879;
        --good: #88e6a8;
        --warn: #ffd37f;
        --bad: #ff9b9b;
        --shadow: 0 32px 70px rgba(0, 0, 0, 0.38);
        --radius: 24px;
        --radius-sm: 16px;
        --mono: "SFMono-Regular", ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas, monospace;
        --sans: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
        --serif: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, serif;
      }}

      * {{ box-sizing: border-box; }}

      body {{
        margin: 0;
        min-height: 100vh;
        font-family: var(--sans);
        color: var(--text);
        background:
          radial-gradient(circle at top left, rgba(96, 214, 201, 0.15), transparent 28%),
          radial-gradient(circle at top right, rgba(242, 200, 121, 0.13), transparent 24%),
          linear-gradient(180deg, #050a14 0%, var(--bg) 100%);
      }}

      .shell {{
        max-width: 1520px;
        margin: 0 auto;
        padding: 26px 22px 72px;
      }}

      .hero {{
        display: grid;
        grid-template-columns: minmax(0, 1.45fr) minmax(320px, 0.78fr);
        gap: 18px;
        align-items: stretch;
      }}

      .panel,
      .hero-main,
      .hero-side,
      .card,
      .footer {{
        background: linear-gradient(180deg, rgba(14, 22, 35, 0.96), rgba(9, 14, 24, 0.96));
        border: 1px solid var(--line);
        box-shadow: var(--shadow);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
      }}

      .hero-main,
      .hero-side {{
        border-radius: 30px;
        padding: 26px;
      }}

      h1 {{
        margin: 0 0 10px;
        font-family: var(--serif);
        font-size: clamp(32px, 4vw, 52px);
        line-height: 0.98;
        letter-spacing: -0.04em;
      }}

      .lede {{
        margin: 0;
        max-width: 72ch;
        line-height: 1.65;
        color: var(--muted);
      }}

      .chips,
      .subtle-row,
      .stat-row {{
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
      }}

      .chips {{
        margin-top: 18px;
      }}

      .chip {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 9px 13px;
        border-radius: 999px;
        border: 1px solid var(--line);
        background: rgba(12, 18, 30, 0.82);
        font-size: 13px;
        color: var(--text);
      }}

      .chip strong {{
        color: var(--accent);
        font-weight: 700;
      }}

      .hero-side {{
        display: grid;
        gap: 14px;
        align-content: start;
      }}

      .hero-side h2,
      .card h2 {{
        margin: 0 0 10px;
        font-size: 18px;
        letter-spacing: -0.02em;
      }}

      .meta {{
        display: grid;
        gap: 8px;
        font-size: 14px;
        color: var(--muted);
      }}

      .meta code,
      .kv code {{
        font-family: var(--mono);
        color: #d9e9ff;
      }}

      .meta strong {{
        color: var(--text);
      }}

      .grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 18px;
        margin-top: 18px;
      }}

      .card {{
        border-radius: var(--radius);
        padding: 18px;
        min-height: 100%;
      }}

      .card[data-section="event-timeline"],
      .card[data-section="evaluation-audit"],
      .card[data-section="replay-trace"],
      .card[data-section="benchmark-layer-status"],
      .card[data-section="version-diff"] {{
        grid-column: 1 / -1;
      }}

      .card[data-section="source-materials"],
      .card[data-section="contribution-records"],
      .card[data-section="source-lineage"],
      .card[data-section="provenance-state"] {{
        grid-column: 1 / -1;
      }}

      .kv-list {{
        display: grid;
        gap: 10px;
      }}

      .kv {{
        display: flex;
        justify-content: space-between;
        gap: 18px;
        padding: 12px 14px;
        border-radius: 16px;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(140, 168, 200, 0.12);
      }}

      .kv.recommended {{
        border-color: rgba(96, 214, 201, 0.35);
        background: rgba(96, 214, 201, 0.08);
      }}

      .kv span {{
        color: var(--muted);
      }}

      .stack {{
        display: grid;
        gap: 12px;
      }}

      .detail-grid {{
        display: grid;
        gap: 12px;
      }}

      .detail-card {{
        padding: 14px 16px;
        border-radius: 16px;
        border: 1px solid rgba(140, 168, 200, 0.16);
        background: rgba(255, 255, 255, 0.03);
        display: grid;
        gap: 10px;
      }}

      .detail-head {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        flex-wrap: wrap;
        align-items: center;
      }}

      .detail-title {{
        font-weight: 650;
      }}

      .pill {{
        display: inline-flex;
        align-items: center;
        padding: 4px 10px;
        border-radius: 999px;
        border: 1px solid rgba(140, 168, 200, 0.2);
        font-size: 12px;
        color: var(--text);
      }}

      .pill.attached {{
        border-color: rgba(136, 230, 168, 0.35);
        color: var(--good);
      }}

      .pill.detached,
      .pill.recompute_pending,
      .pill.incoming,
      .pill.transient {{
        border-color: rgba(255, 211, 127, 0.35);
        color: var(--warn);
      }}

      .pill.current,
      .pill.active,
      .pill.stable,
      .pill.branched {{
        border-color: rgba(136, 230, 168, 0.32);
        color: var(--good);
      }}

      .pill.pass,
      .pill.passed,
      .pill.release-ready {{
        border-color: rgba(136, 230, 168, 0.32);
        color: var(--good);
      }}

      .pill.blocked,
      .pill.fail,
      .pill.needs-hardening {{
        border-color: rgba(255, 155, 155, 0.32);
        color: var(--bad);
      }}

      .pill.superseded,
      .pill.archived,
      .pill.tombstone,
      .pill.deleted {{
        border-color: rgba(255, 155, 155, 0.32);
        color: var(--bad);
      }}

      .chain {{
        font-family: var(--mono);
        color: var(--muted);
        font-size: 12px;
        line-height: 1.5;
        word-break: break-word;
      }}

      .note {{
        padding: 14px 16px;
        border-radius: 16px;
        border: 1px solid rgba(96, 214, 201, 0.2);
        background: rgba(96, 214, 201, 0.08);
        color: #dff8f4;
        line-height: 1.55;
      }}

      .note.warn {{
        border-color: rgba(242, 200, 121, 0.22);
        background: rgba(242, 200, 121, 0.08);
        color: #fff1cf;
      }}

      .timeline {{
        display: grid;
        gap: 12px;
      }}

      .timeline-item {{
        display: grid;
        gap: 8px;
        padding: 15px 16px;
        border-radius: 18px;
        border: 1px solid rgba(140, 168, 200, 0.15);
        background: rgba(255, 255, 255, 0.03);
      }}

      .timeline-head {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        flex-wrap: wrap;
      }}

      .timeline-title {{
        font-weight: 650;
      }}

      .timeline-meta {{
        font-size: 12px;
        color: var(--muted);
        font-family: var(--mono);
      }}

      .severity {{
        padding: 4px 9px;
        border-radius: 999px;
        border: 1px solid rgba(140, 168, 200, 0.18);
        font-size: 12px;
      }}

      .severity.info {{
        color: var(--good);
      }}

      .severity.warn {{
        color: var(--warn);
      }}

      .severity.error {{
        color: var(--bad);
      }}

      .footer {{
        margin-top: 18px;
        border-radius: 22px;
        padding: 18px;
      }}

      .footer-grid {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 14px;
      }}

      .footer ul {{
        margin: 8px 0 0;
        padding-left: 18px;
        color: var(--muted);
        line-height: 1.6;
      }}

      .footer li + li {{
        margin-top: 4px;
      }}

      @media (max-width: 1120px) {{
        .hero,
        .grid,
        .footer-grid {{
          grid-template-columns: 1fr;
        }}
      }}

      @media (max-width: 720px) {{
        .shell {{
          padding: 18px 14px 56px;
        }}

        .hero-main,
        .hero-side,
        .card,
        .footer {{
          border-radius: 20px;
          padding: 16px;
        }}

        .grid {{
          gap: 14px;
        }}
      }}
    </style>
  </head>
  <body>
    <div class="shell">
      <header class="hero">
        <section class="hero-main">
          <h1>Learning Agent Shell</h1>
          <p class="lede">
            This screen is the product-grade shell for the learning agent. It shows the current target,
            clarification conversation, baseline vector, curriculum, memory, provenance, and runtime events
            without introducing target clarification, baseline computation, or curriculum logic in the shell.
          </p>
          <div class="chips" aria-label="runtime summary chips">
            <span class="chip"><strong>Target</strong> {escape(target_chip)}</span>
            <span class="chip"><strong>Clarification</strong> {escape(clarification_chip)}</span>
            <span class="chip"><strong>Curriculum</strong> {escape(curriculum_chip)}</span>
            <span class="chip"><strong>Memory</strong> {escape(memory_chip)}</span>
            <span class="chip"><strong>Revision</strong> {revision_chip}</span>
            <span class="chip"><strong>Memory buckets</strong> {escape(memory_bucket_chip)}</span>
            <span class="chip"><strong>Provenance</strong> {escape(provenance_chip)}</span>
            <span class="chip"><strong>Audit</strong> {audit_chip}</span>
          </div>
        </section>
        <aside class="hero-side" data-section="adapter-boundary">
          <h2>Backend boundary</h2>
          <div class="meta">
            <div><strong>Adapter</strong> <code>{escape(state.adapter_boundary.name)}</code></div>
            <div><strong>Read</strong> <code>{escape(", ".join(state.adapter_boundary.read_methods))}</code></div>
            <div><strong>Write</strong> <code>{escape(", ".join(state.adapter_boundary.write_methods))}</code></div>
          </div>
          <div class="note">
            {escape(" • ".join(state.adapter_boundary.guarantees))}
          </div>
          <div class="note {'warn' if not audit_report.release_gate_passed else ''}">
            <strong>Evaluation hardening</strong>
            <div>Release gate: {escape('passed' if audit_report.release_gate_passed else 'blocked')}</div>
            <div>Hardening status: {escape(audit_report.hardening_status)}</div>
            <div>Failure reason: {escape(audit_report.failure_reason)}</div>
          </div>
        </aside>
      </header>

      <main class="grid">
        <section class="card" data-section="current-target">
          <h2>Current target</h2>
          <div class="kv-list">
            <div class="kv"><span>Target ID</span><code>{escape(state.current_target.target_id)}</code></div>
            <div class="kv"><span>Label</span><code>{escape(state.current_target.label)}</code></div>
            <div class="kv"><span>Status</span><code>{escape(state.current_target.status)}</code></div>
            <div class="kv"><span>Converged</span><code>{escape(str(state.target_flow.target_converged).lower())}</code></div>
            <div class="kv"><span>Confidence</span><code>{state.current_target.confidence:.2f}</code></div>
            <div class="kv"><span>Source</span><code>{escape(state.current_target.source)}</code></div>
            <div class="kv"><span>Provenance</span><code>{escape(", ".join(state.current_target.provenance_refs))}</code></div>
          </div>
        </section>

        <section class="card" data-section="target-revision-history">
          <h2>Target revision history</h2>
          <div class="stack">
            <div class="note">
              <strong>Current target</strong>
              <div>{escape(state.current_target.target_id)} · {escape(state.current_target.label)}</div>
              <div>{escape(state.current_target.status)} · {state.current_target.confidence:.2f}</div>
            </div>
            <div class="note warn">
              <strong>Incoming target</strong>
              <div>{escape(state.target_revision.incoming_target.target_id)} · {escape(state.target_revision.incoming_target.label)}</div>
              <div>{escape(state.target_revision.incoming_target.status)} · {state.target_revision.incoming_target.confidence:.2f}</div>
              <div>{escape(state.target_revision.incoming_target.source)}</div>
            </div>
            <div class="detail-grid">
              {''.join(_render_target_revision_item(record) for record in state.target_revision.revision_history)}
            </div>
            <div class="note">
              <strong>Revision chain note</strong>
              <div>{escape(state.target_revision.revision_chain_note)}</div>
            </div>
          </div>
        </section>

        <section class="card" data-section="target-clarification">
          <h2>Clarification conversation</h2>
          <div class="stack">
            <div class="note">
              <strong>Clarification status</strong>
              <div>{escape(state.target_flow.target_convergence_state)}</div>
              <div>{escape(state.target_flow.convergence_reason)}</div>
            </div>
            {''.join(_render_clarification_turn(turn) for turn in state.target_flow.request.clarification_rounds)}
            <div class="note">
              <strong>Candidate targets</strong>
              <div class="stack">
                {''.join(_render_candidate_target(candidate, recommended=(candidate == state.target_flow.recommended_target)) for candidate in state.target_flow.candidate_targets)}
              </div>
            </div>
            <div class="note">
              <strong>Recommended target</strong>
              <div>{escape(state.target_flow.recommended_target.label if state.target_flow.recommended_target else state.target_flow.resolved_target)}</div>
            </div>
            <div class="note">
              <strong>Recommendation reason</strong>
              <div>{escape(state.target_flow.clarification_result.recommendation_reason or state.target_flow.convergence_reason)}</div>
            </div>
            <div class="note">
              <strong>Target converged</strong>
              <div>{escape(str(state.target_flow.target_converged).lower())}</div>
              <div>{escape(state.target_flow.resolved_target)}</div>
            </div>
          </div>
        </section>

        <section class="card" data-section="baseline">
          <h2>Baseline result</h2>
          <div class="kv-list">
            <div class="kv"><span>Baseline ID</span><code>{escape(state.baseline.baseline_id)}</code></div>
            <div class="kv"><span>Status</span><code>{escape(state.baseline.status)}</code></div>
            <div class="kv"><span>Placement</span><code>{escape(state.baseline.placement_stage)}</code></div>
            <div class="kv"><span>Rubric</span><code>{escape(" | ".join(state.baseline.rubric_summary))}</code></div>
            <div class="kv"><span>Diagnostics</span><code>{escape(" | ".join(state.baseline.diagnostic_notes))}</code></div>
            <div class="kv"><span>Vector</span><code>{escape(_format_baseline_vector(state.target_flow.baseline_vector))}</code></div>
            <div class="kv"><span>Placement rationale</span><code>{escape(state.target_flow.baseline_vector.curriculum_placement.rationale)}</code></div>
            <div class="kv"><span>Updated</span><code>{escape(_format_timestamp(state.baseline.updated_at))}</code></div>
          </div>
        </section>

        <section class="card" data-section="curriculum-state">
          <h2>Curriculum state</h2>
          <div class="kv-list">
            <div class="kv"><span>Curriculum ID</span><code>{escape(state.curriculum.curriculum_id)}</code></div>
            <div class="kv"><span>Lifecycle</span><code>{escape(state.curriculum.lifecycle_state)}</code></div>
            <div class="kv"><span>Version</span><code>{escape(state.curriculum.version)}</code></div>
            <div class="kv"><span>Entry stage</span><code>{escape(state.curriculum.entry_stage)}</code></div>
            <div class="kv"><span>Current stage</span><code>{escape(state.curriculum.current_stage)}</code></div>
            <div class="kv"><span>Next action</span><code>{escape(state.curriculum.next_action)}</code></div>
            <div class="kv"><span>Checkpoint</span><code>{escape(state.curriculum.checkpoint_state)}</code></div>
            <div class="kv"><span>Review</span><code>{escape(state.curriculum.review_state)}</code></div>
          </div>
        </section>

        <section class="card" data-section="curriculum-version-chain">
          <h2>Curriculum version chain</h2>
          <div class="detail-grid">
            {''.join(_render_curriculum_version_item(version) for version in state.curriculum.version_chain)}
          </div>
        </section>

        <section class="card" data-section="curriculum-execution">
          <h2>Curriculum execution</h2>
          <div class="stack">
            <div class="note">
              <strong>Curriculum progression</strong>
              <div>{escape(state.curriculum.execution.curriculum_progression)}</div>
              <div>Current stage: {escape(state.curriculum.execution.current_stage)}</div>
            </div>
            <div class="note">
              <strong>Review status</strong>
              <div>{escape(state.curriculum.execution.review_status)}</div>
            </div>
            <div class="note">
              <strong>Remediation status</strong>
              <div>{escape(state.curriculum.execution.remediation_status)}</div>
            </div>
            <div class="note">
              <strong>Checkpoint list</strong>
              <div class="detail-grid">
                {''.join(_render_stage_execution_item(stage) for stage in state.curriculum.execution.checkpoint_list)}
              </div>
            </div>
          </div>
        </section>

        <section class="card" data-section="memory-state">
          <h2>Memory state</h2>
          <div class="stack">
            <div class="note">
              <strong>Short-term</strong>
              <div>{escape(" • ".join(state.memory.short_term_summary))}</div>
            </div>
            <div class="note">
              <strong>Long-term</strong>
              <div>{escape(" • ".join(state.memory.long_term_summary))}</div>
            </div>
            <div class="note">
              <strong>Stable / transient / tombstone</strong>
              <div>{escape(memory_bucket_chip)}</div>
              <div>{escape(state.memory.retention_note)}</div>
            </div>
            <div class="detail-grid">
              {''.join(_render_memory_entry_item(entry) for entry in state.memory.entries)}
            </div>
            <div class="kv"><span>Validation</span><code>{escape(state.memory.validation_state)}</code></div>
            <div class="kv"><span>Visibility</span><code>{escape(state.memory.visibility_state)}</code></div>
            <div class="kv"><span>Retention</span><code>{escape(state.memory.retention_note)}</code></div>
          </div>
        </section>

        <section class="card" data-section="source-materials">
          <h2>资料列表</h2>
          <div class="detail-grid">
            {''.join(_render_source_material_item(material) for material in state.provenance.source_materials)}
          </div>
        </section>

        <section class="card" data-section="contribution-records">
          <h2>Contribution record</h2>
          <div class="detail-grid">
            {''.join(_render_contribution_record_item(record) for record in state.provenance.contribution_records)}
          </div>
        </section>

        <section class="card" data-section="source-lineage">
          <h2>来源链路</h2>
          <div class="detail-grid">
            {''.join(_render_graph_node_item(node) for node in state.provenance.graph_nodes)}
          </div>
        </section>

        <section class="card" data-section="provenance-state">
          <h2>Source / provenance state</h2>
          <div class="kv-list">
            <div class="kv"><span>Source materials</span><code>{state.provenance.source_material_count}</code></div>
            <div class="kv"><span>Contributions</span><code>{state.provenance.contribution_count}</code></div>
            <div class="kv"><span>Attached</span><code>{state.provenance.attached_count}</code></div>
            <div class="kv"><span>Detached</span><code>{state.provenance.detached_count}</code></div>
            <div class="kv"><span>Recompute pending</span><code>{state.provenance.recompute_pending_count}</code></div>
            <div class="kv"><span>Latest operation</span><code>{escape(state.provenance.latest_operation)}</code></div>
          </div>
        </section>

        <section class="card" data-section="evaluation-audit">
          <h2>Audit report</h2>
          <div class="stack">
            <div class="note">
              <strong>Release gate / hardening</strong>
              <div>Release gate: {escape('passed' if audit_report.release_gate_passed else 'blocked')}</div>
              <div>Hardening status: {escape(audit_report.hardening_status)}</div>
              <div>Generated at: {escape(_format_timestamp(audit_report.generated_at))}</div>
            </div>
            <div class="note warn">
              <strong>Failure reason</strong>
              <div>{escape(audit_report.failure_reason)}</div>
            </div>
            <div class="detail-grid">
              {''.join(_render_audit_dimension_item(name, score, audit_report.release_gate_passed) for name, score in audit_report.dimension_scores.items())}
            </div>
            <div class="detail-grid">
              {_render_audit_check_group("Source provenance checks", audit_report.source_traceability_checks)}
              {_render_audit_check_group("Memory utility checks", audit_report.memory_utility_checks)}
              {_render_audit_check_group("Checkpoint effectiveness", audit_report.checkpoint_effectiveness_checks)}
            </div>
          </div>
        </section>

        <section class="card" data-section="replay-trace">
          <h2>Replay trace</h2>
          <div class="kv-list">
            <div class="kv"><span>Runtime events</span><code>{audit_report.trace_replay.runtime_event_count}</code></div>
            <div class="kv"><span>Provenance records</span><code>{audit_report.trace_replay.provenance_record_count}</code></div>
            <div class="kv"><span>Version history entries</span><code>{audit_report.trace_replay.version_history_count}</code></div>
            <div class="kv"><span>Event types</span><code>{escape(' | '.join(audit_report.trace_replay.runtime_event_types))}</code></div>
            <div class="kv"><span>Provenance chain</span><code>{escape(' | '.join(audit_report.trace_replay.provenance_chain_ids))}</code></div>
            <div class="kv"><span>Version states</span><code>{escape(' | '.join(audit_report.trace_replay.version_history_states))}</code></div>
            <div class="kv"><span>Latest version</span><code>{escape(str(audit_report.trace_replay.latest_version_id))}</code></div>
            <div class="kv"><span>Replay order</span><code>{escape(' → '.join(audit_report.trace_replay.replay_order))}</code></div>
            <div class="kv"><span>Integrity</span><code>{escape(str(audit_report.trace_replay.provenance_chain_valid).lower())} / {escape(str(audit_report.trace_replay.state_reconstruction_valid).lower())}</code></div>
          </div>
        </section>

        <section class="card" data-section="benchmark-layer-status">
          <h2>Benchmark layer status</h2>
          <div class="detail-grid">
            {''.join(_render_benchmark_layer_status(layer) for layer in audit_report.benchmark_layer_statuses)}
          </div>
          <div class="note">
            <strong>Offline responsibilities</strong>
            <div>{escape(' • '.join(audit_report.offline_responsibilities))}</div>
          </div>
          <div class="note">
            <strong>Online responsibilities</strong>
            <div>{escape(' • '.join(audit_report.online_responsibilities))}</div>
          </div>
        </section>

        <section class="card" data-section="version-diff">
          <h2>Version diff</h2>
          <div class="detail-grid">
            {''.join(_render_version_diff_item(diff) for diff in audit_report.version_diffs)}
          </div>
        </section>

        <section class="card" data-section="event-timeline">
          <h2>Event timeline</h2>
          <div class="timeline">
            {''.join(_render_event_item(event) for event in state.event_log.entries)}
          </div>
        </section>
      </main>

      <footer class="footer">
        <div class="footer-grid">
          <section>
            <h2>Boundary guarantees</h2>
            <ul>
              {''.join(f"<li>{escape(item)}</li>" for item in state.adapter_boundary.guarantees)}
            </ul>
          </section>
          <section>
            <h2>Issue scope guardrails</h2>
            <ul>
              <li>No target clarification or baseline computation logic in the shell.</li>
              <li>No curriculum business logic.</li>
              <li>Mock and real providers must share the same snapshot schema.</li>
            </ul>
          </section>
        </div>
      </footer>
    </div>
  </body>
</html>
"""


def build_dashboard_app(adapter: LearningAgentAdapter):
    def application(environ, start_response):
        path = environ.get("PATH_INFO", "/")
        if path not in ("/", ""):
            start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
            return [b"Not Found"]

        html = render_dashboard_html(adapter.load_runtime_state())
        body = html.encode("utf-8")
        start_response(
            "200 OK",
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Content-Length", str(len(body))),
            ],
        )
        return [body]

    return application


def serve_dashboard(adapter: LearningAgentAdapter, *, host: str = "127.0.0.1", port: int = 4170) -> None:
    application = build_dashboard_app(adapter)
    with make_server(host, port, application) as server:
        print(f"Learning Agent shell listening on http://{host}:{port}")
        server.serve_forever()


def _render_event_item(event: RuntimeEvent) -> str:
    provenance = ", ".join(event.provenance_refs) or "none"
    state_refs = ", ".join(event.state_refs) or "none"
    timestamp = _format_timestamp(event.occurred_at)
    payload_text = ", ".join(f"{key}={value}" for key, value in event.payload.items()) or "no payload"
    return f"""
      <article class="timeline-item" data-event-id="{escape(event.event_id)}">
        <div class="timeline-head">
          <div class="timeline-title">{escape(event.title)}</div>
          <div class="severity {escape(event.severity)}">{escape(event.severity)}</div>
        </div>
        <div>{escape(event.summary)}</div>
        <div class="timeline-meta">{escape(timestamp)} • {escape(event.event_type)} • {escape(event.actor)}</div>
        <div class="timeline-meta">provenance: {escape(provenance)} • state refs: {escape(state_refs)} • payload: {escape(payload_text)}</div>
      </article>
    """


def _render_audit_dimension_item(name: str, score: float, release_gate_passed: bool) -> str:
    floors = {
        "target clarification convergence": 0.80,
        "baseline placement accuracy": 0.80,
        "curriculum quality": 0.85,
        "checkpoint effectiveness": 0.80,
        "review retention": 0.75,
        "memory usefulness": 0.70,
        "source traceability": 1.00,
        "detach / rollback correctness": 1.00,
    }
    floor = floors.get(name, 0.0)
    passed = score >= floor
    label = "pass" if passed and release_gate_passed else "blocked" if not passed else "pass"
    return f"""
      <article class="detail-card" data-dimension-name="{escape(name)}">
        <div class="detail-head">
          <div class="detail-title">{escape(name)}</div>
          <span class="pill {escape(label)}">{escape(label)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Score</span><code>{score:.2f}</code></div>
          <div class="kv"><span>Floor</span><code>{floor:.2f}</code></div>
        </div>
      </article>
    """


def _render_audit_check_group(title: str, checks) -> str:
    return f"""
      <article class="detail-card">
        <div class="detail-head">
          <div class="detail-title">{escape(title)}</div>
          <span class="pill">checks</span>
        </div>
        <div class="detail-grid">
          {''.join(_render_audit_check_item(check) for check in checks)}
        </div>
      </article>
    """


def _render_audit_check_item(check) -> str:
    return f"""
      <article class="detail-card">
        <div class="detail-head">
          <div class="detail-title">{escape(check.name)}</div>
          <span class="pill {escape(check.status)}">{escape(check.status)}</span>
        </div>
        <div>{escape(check.summary)}</div>
      </article>
    """


def _render_benchmark_layer_status(layer) -> str:
    return f"""
      <article class="detail-card" data-layer-name="{escape(layer.name)}">
        <div class="detail-head">
          <div class="detail-title">{escape(layer.name)}</div>
          <span class="pill {escape(layer.status)}">{escape(layer.status)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Scope</span><code>{escape(layer.scope)}</code></div>
          <div class="kv"><span>Scenarios</span><code>{escape(' | '.join(layer.scenario_ids))}</code></div>
        </div>
        <div class="note">
          <strong>Evidence</strong>
          <div>{escape(' • '.join(layer.evidence))}</div>
          {f'<div>{escape(layer.failure_reason)}</div>' if layer.failure_reason else ''}
        </div>
      </article>
    """


def _render_version_diff_item(diff) -> str:
    base_version = diff.base_version_id or "root"
    base_status = diff.base_status or "none"
    changed_fields = ", ".join(diff.changed_fields) or "none"
    return f"""
      <article class="detail-card" data-version-id="{escape(diff.version_id)}">
        <div class="detail-head">
          <div class="detail-title">{escape(diff.version_id)}</div>
          <span class="pill {escape(diff.change_type)}">{escape(diff.change_type)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Base version</span><code>{escape(base_version)}</code></div>
          <div class="kv"><span>Base status</span><code>{escape(base_status)}</code></div>
          <div class="kv"><span>Current status</span><code>{escape(diff.status)}</code></div>
          <div class="kv"><span>Changed fields</span><code>{escape(changed_fields)}</code></div>
        </div>
        <div class="note">
          <strong>Diff summary</strong>
          <div>{escape(diff.summary)}</div>
        </div>
      </article>
    """


def _render_source_material_item(material: SourceMaterialState) -> str:
    chain = " -> ".join(material.source_chain) if material.source_chain else "none"
    scope = ", ".join(material.authorization_scope) or "none"
    return f"""
      <article class="detail-card" data-source-material-id="{escape(material.source_material_id)}">
        <div class="detail-head">
          <div class="detail-title">{escape(material.source_material_id)}</div>
          <span class="pill">{escape(material.ingest_status)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Type</span><code>{escape(material.source_type)}</code></div>
          <div class="kv"><span>Origin</span><code>{escape(material.origin_uri)}</code></div>
          <div class="kv"><span>Raw payload</span><code>{escape(material.raw_location)}</code></div>
          <div class="kv"><span>Authorization</span><code>{escape(scope)}</code></div>
        </div>
        <div class="chain"><strong>Source chain</strong> {escape(chain)}</div>
      </article>
    """


def _render_contribution_record_item(record: ContributionRecordState) -> str:
    supersedes = record.supersedes_contribution_id or "none"
    lineage = " -> ".join(record.transformation_lineage) if record.transformation_lineage else "none"
    derived = ", ".join(record.derived_entry_ids) or "none"
    return f"""
      <article class="detail-card" data-contribution-id="{escape(record.contribution_id)}">
        <div class="detail-head">
          <div class="detail-title">{escape(record.contribution_id)}</div>
          <span class="pill {escape(record.detach_state)}">{escape(record.detach_state)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Source material</span><code>{escape(record.source_material_id)}</code></div>
          <div class="kv"><span>Plugin</span><code>{escape(record.plugin_id)}@{escape(record.plugin_version)}</code></div>
          <div class="kv"><span>Version</span><code>v{record.version}</code></div>
          <div class="kv"><span>Confidence</span><code>{record.confidence:.2f}</code></div>
          <div class="kv"><span>Supersedes</span><code>{escape(supersedes)}</code></div>
          <div class="kv"><span>Derived entries</span><code>{escape(derived)}</code></div>
        </div>
        <div class="chain"><strong>Transformation lineage</strong> {escape(lineage)}</div>
      </article>
    """


def _render_graph_node_item(node: ContributionGraphNodeState) -> str:
    parents = ", ".join(node.parent_ids) or "none"
    children = ", ".join(node.child_ids) or "none"
    return f"""
      <article class="detail-card" data-graph-node-id="{escape(node.node_id)}">
        <div class="detail-head">
          <div class="detail-title">{escape(node.node_id)}</div>
          <span class="pill {escape(node.status)}">{escape(node.status)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Parents</span><code>{escape(parents)}</code></div>
          <div class="kv"><span>Children</span><code>{escape(children)}</code></div>
          <div class="kv"><span>Recompute</span><code>{escape(str(node.recompute_flag).lower())}</code></div>
        </div>
      </article>
    """


def _render_stage_execution_item(stage: "CurriculumStageExecution") -> str:
    return f"""
      <article class="detail-card" data-stage-name="{escape(stage.stage_name)}">
        <div class="detail-head">
          <div class="detail-title">{escape(stage.stage_name)}</div>
          <span class="pill {escape(stage.stage_status)}">{escape(stage.stage_status)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Order</span><code>{stage.order}</code></div>
          <div class="kv"><span>Checkpoint</span><code>{escape(stage.checkpoint_plan.checkpoint_id)}</code></div>
          <div class="kv"><span>Checkpoint status</span><code>{escape(stage.checkpoint_status)}</code></div>
          <div class="kv"><span>Checkpoint action</span><code>{escape(stage.checkpoint_execution.next_action)}</code></div>
          <div class="kv"><span>Review probe</span><code>{escape(stage.review_plan.review_probe_id)}</code></div>
          <div class="kv"><span>Review status</span><code>{escape(stage.review_status)}</code></div>
          <div class="kv"><span>Review mode</span><code>{escape(stage.review_execution.feedback_mode)}</code></div>
          <div class="kv"><span>Remediation</span><code>{escape(stage.remediation_status)}</code></div>
        </div>
        <div class="note">
          <strong>Pass criteria</strong>
          <div>{escape(" / ".join(stage.checkpoint_plan.pass_criteria))}</div>
          <div>{escape(" / ".join(f"{threshold:.2f}" for threshold in stage.checkpoint_plan.pass_thresholds))}</div>
          <div>{escape(" -> ".join(stage.checkpoint_plan.remediation_steps))}</div>
        </div>
      </article>
    """


def _render_target_revision_item(record: TargetRevisionRecordState) -> str:
    return f"""
      <article class="detail-card" data-target-revision-id="{escape(record.revision_id)}">
        <div class="detail-head">
          <div class="detail-title">{escape(record.revision_id)}</div>
          <span class="pill {escape(record.state)}">{escape(record.state)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Mode</span><code>{escape(record.mode)}</code></div>
          <div class="kv"><span>From</span><code>{escape(record.from_target_id)}</code></div>
          <div class="kv"><span>To</span><code>{escape(record.to_target_id)}</code></div>
          <div class="kv"><span>Created</span><code>{escape(_format_timestamp(record.created_at))}</code></div>
        </div>
        <div class="note">
          <strong>Revision path</strong>
          <div>{escape(record.from_label)} -> {escape(record.to_label)}</div>
          <div>{escape(record.rationale)}</div>
        </div>
      </article>
    """


def _render_curriculum_version_item(version: CurriculumVersionState) -> str:
    parent = version.parent_version_id or "none"
    mode = version.revision_mode or "root"
    return f"""
      <article class="detail-card" data-curriculum-version-id="{escape(version.version_id)}">
        <div class="detail-head">
          <div class="detail-title">{escape(version.version_id)}</div>
          <span class="pill {escape(version.status)}">{escape(version.status)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Mode</span><code>{escape(mode)}</code></div>
          <div class="kv"><span>Parent</span><code>{escape(parent)}</code></div>
          <div class="kv"><span>Target</span><code>{escape(version.target_label)}</code></div>
        </div>
        <div class="chain"><strong>History note</strong> {escape(version.note)}</div>
      </article>
    """


def _render_memory_entry_item(entry: MemoryEntryState) -> str:
    provenance = ", ".join(entry.provenance_refs) or "none"
    return f"""
      <article class="detail-card" data-memory-id="{escape(entry.memory_id)}">
        <div class="detail-head">
          <div class="detail-title">{escape(entry.memory_id)}</div>
          <span class="pill {escape(entry.bucket)}">{escape(entry.bucket)}</span>
        </div>
        <div class="kv-list">
          <div class="kv"><span>Tier</span><code>{escape(entry.storage_tier)}</code></div>
          <div class="kv"><span>Stability</span><code>{escape(entry.stability)}</code></div>
          <div class="kv"><span>Visibility</span><code>{escape(entry.visibility)}</code></div>
          <div class="kv"><span>Status</span><code>{escape(entry.status)}</code></div>
          <div class="kv"><span>Scope</span><code>{escape(entry.scope)}</code></div>
        </div>
        <div class="note">
          <strong>Content</strong>
          <div>{escape(entry.content)}</div>
          <div>Provenance: {escape(provenance)}</div>
        </div>
      </article>
    """


def _render_clarification_turn(turn) -> str:
    state_label = "clear" if turn.is_clear else "ambiguous"
    return f"""
      <div class="note">
        <strong>Round {turn.round_number}</strong>
        <div><span class="chip"><strong>{escape(state_label)}</strong></span></div>
        <div><strong>Question</strong> {escape(turn.question)}</div>
        <div><strong>Answer</strong> {escape(turn.answer)}</div>
      </div>
    """


def _render_candidate_target(candidate, *, recommended: bool) -> str:
    class_name = "kv recommended" if recommended else "kv"
    return (
        f'<div class="{class_name}">'
        f'<span>{escape(candidate.label)}</span>'
        f'<code>{candidate.confidence:.2f}</code>'
        f"</div>"
    )


def _format_baseline_diagnostics(vector) -> tuple[str, ...]:
    lines = []
    for prerequisite in vector.prerequisites:
        lines.append(
            f"{prerequisite.prerequisite_id}: {prerequisite.score} ({'; '.join(prerequisite.evidence) or 'no evidence'})"
        )
    lines.append(
        f"misconception_profile: {vector.misconception_profile.score} ({'; '.join(vector.misconception_profile.evidence) or 'no evidence'})"
    )
    lines.append(
        f"application_readiness: {vector.application_readiness.score} ({'; '.join(vector.application_readiness.evidence) or 'no evidence'})"
    )
    lines.append(f"fluency: {vector.fluency.score} ({'; '.join(vector.fluency.evidence) or 'no evidence'})")
    lines.append(
        f"self_regulation: {vector.self_regulation.score} ({'; '.join(vector.self_regulation.evidence) or 'no evidence'})"
    )
    if vector.representation_tool_familiarity is not None:
        lines.append(
            "representation_tool_familiarity: "
            f"{vector.representation_tool_familiarity.score} "
            f"({'; '.join(vector.representation_tool_familiarity.evidence) or 'no evidence'})"
        )
    return tuple(lines)


def _format_baseline_vector(vector) -> str:
    scores = vector.dimension_scores()
    prerequisite_scores = scores["prerequisites"]
    ordered_dimensions = [
        f"prerequisites={prerequisite_scores}",
        f"misconception_profile={scores['misconception_profile']}",
        f"application_readiness={scores['application_readiness']}",
        f"fluency={scores['fluency']}",
        f"self_regulation={scores['self_regulation']}",
    ]
    if "representation_tool_familiarity" in scores:
        ordered_dimensions.append(f"representation_tool_familiarity={scores['representation_tool_familiarity']}")
    return " | ".join(str(item) for item in ordered_dimensions)


def _format_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

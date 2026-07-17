from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field, replace
from html import escape
from typing import Callable, Iterable
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import make_server

from .provenance import SUPPORTED_SOURCE_TYPES
from .retention_matrix import RetentionMatrix
from .runtime_policy import LEARNING_RUNTIME_POLICY
from .runtime_shell import build_mock_runtime_state


_VIEW_ORDER = ("home", "materials", "path", "history", "settings")
_LANG_ORDER = ("zh", "en")


@dataclass(frozen=True)
class WorkspaceViewCopy:
    zh_title: str
    en_title: str
    zh_kicker: str
    en_kicker: str
    zh_description: str
    en_description: str


@dataclass(frozen=True)
class WorkspaceConversationTurn:
    role: str
    zh_speaker: str
    en_speaker: str
    zh_text: str
    en_text: str


@dataclass(frozen=True)
class WorkspaceSummaryCard:
    zh_label: str
    en_label: str
    zh_value: str
    en_value: str
    zh_body: str
    en_body: str


@dataclass(frozen=True)
class WorkspaceHomeSnapshot:
    current_target_zh: str
    current_target_en: str
    current_stage_zh: str
    current_stage_en: str
    conversation: tuple[WorkspaceConversationTurn, ...]
    baseline: WorkspaceSummaryCard
    next_checkpoint: WorkspaceSummaryCard
    learning_memory: WorkspaceSummaryCard
    composer_zh: str
    composer_en: str


@dataclass(frozen=True)
class WorkspacePathStageCard:
    stage_name: str
    stage_label: str
    order: int
    stage_status: str
    objective: str
    checkpoint_id: str
    checkpoint_status: str
    checkpoint_action: str
    review_probe_id: str
    review_status: str
    remediation_status: str
    remediation_before_rollback: bool
    rollback_order: str
    remediation_steps: tuple[str, ...]
    continue_link: str
    stage_note: str


@dataclass(frozen=True)
class WorkspacePathVersionCard:
    version_id: str
    status: str
    target_label: str


@dataclass(frozen=True)
class WorkspacePathSnapshot:
    curriculum_id: str
    lifecycle_state: str
    current_stage: str
    curriculum_progression: str
    checkpoint_state: str
    review_state: str
    remediation_state: str
    version_history_note: str
    stages: tuple[WorkspacePathStageCard, ...]
    version_history: tuple[WorkspacePathVersionCard, ...]


@dataclass(frozen=True)
class MaterialsProcessingStep:
    label: str
    value: str
    state: str


@dataclass(frozen=True)
class MaterialsSourceCard:
    source_material_id: str
    source_type: str
    ingest_status: str
    origin_uri: str
    authorization_scope: tuple[str, ...]
    processing_steps: tuple[MaterialsProcessingStep, ...]
    contribution_ids: tuple[str, ...]
    confidence: str
    detach_state: str
    recompute_state: str
    summary_note: str


@dataclass(frozen=True)
class MaterialsContributionCard:
    contribution_id: str
    source_material_id: str
    plugin_id: str
    plugin_version: str
    version: str
    confidence: str
    detach_state: str
    transformation_lineage: tuple[str, ...]
    derived_entry_ids: tuple[str, ...]
    provenance_note: str


@dataclass(frozen=True)
class MaterialsProvenanceSnapshot:
    supported_source_types: tuple[str, ...]
    source_material_count: int
    contribution_count: int
    average_confidence: str
    confidence_range: str
    attached_count: int
    detached_count: int
    recompute_pending_count: int
    latest_operation: str
    updated_at: str


@dataclass(frozen=True)
class MaterialsLibrarySnapshot:
    supported_source_types: tuple[str, ...]
    source_materials: tuple[MaterialsSourceCard, ...]
    contribution_records: tuple[MaterialsContributionCard, ...]
    provenance_summary: MaterialsProvenanceSnapshot


@dataclass(frozen=True)
class WorkspaceHistoryRevisionCard:
    revision_id: str
    mode: str
    state: str
    from_label: str
    to_label: str
    rationale: str
    created_at: str


@dataclass(frozen=True)
class WorkspaceHistoryVersionCard:
    version_id: str
    status: str
    revision_mode: str | None
    parent_version_id: str | None
    target_label: str
    note: str


@dataclass(frozen=True)
class WorkspaceHistoryEventCard:
    event_type: str
    severity: str
    title: str
    summary: str
    occurred_at: str


@dataclass(frozen=True)
class WorkspaceHistorySnapshot:
    revision_mode: str
    revision_chain_note: str
    revision_records: tuple[WorkspaceHistoryRevisionCard, ...]
    curriculum_id: str
    lifecycle_state: str
    version_history_note: str
    version_history: tuple[WorkspaceHistoryVersionCard, ...]
    runtime_event_total: int
    runtime_event_severities: tuple[tuple[str, int], ...]
    runtime_event_types: tuple[tuple[str, int], ...]
    latest_runtime_event: WorkspaceHistoryEventCard
    release_gate_passed: bool
    hardening_status: str
    failure_reason: str
    overall_score: str
    dimension_scores: tuple[tuple[str, str], ...]
    trace_replay_count: int
    provenance_record_count: int
    replay_order: tuple[str, ...]
    trace_version_history_count: int
    trace_latest_version_id: str | None


@dataclass(frozen=True)
class WorkspaceSettingsSnapshot:
    active_lang: str
    language_note: str
    import_export_note: str
    memory_note: str
    lifecycle_note: str
    policy_note: str
    retention_rows: tuple[tuple[str, str, str, str, str], ...]
    memory_policy_rows: tuple[tuple[str, str], ...]
    token_budget_rows: tuple[tuple[str, str], ...]
    review_cadence_rows: tuple[tuple[str, str], ...]
    checkpoint_rows: tuple[tuple[str, str], ...]


def _build_default_home_snapshot() -> WorkspaceHomeSnapshot:
    runtime_state = _build_workspace_runtime_state()
    return WorkspaceHomeSnapshot(
        current_target_zh=f"当前目标：{runtime_state.current_target.label}",
        current_target_en=f"Current target: {runtime_state.current_target.label}",
        current_stage_zh=f"当前阶段：{runtime_state.curriculum.current_stage}",
        current_stage_en=f"Current stage: {runtime_state.curriculum.current_stage}",
        conversation=(
            WorkspaceConversationTurn(
                role="system",
                zh_speaker="系统",
                en_speaker="System",
                zh_text="这里是学习工作台首页。先沿着对话继续，再看右侧摘要。",
                en_text="This is the learning workspace home. Continue through the conversation first, then use the compact summaries on the right.",
            ),
            WorkspaceConversationTurn(
                role="user",
                zh_speaker="你",
                en_speaker="You",
                zh_text="我现在最该关注什么？",
                en_text="What should I pay attention to right now?",
            ),
            WorkspaceConversationTurn(
                role="assistant",
                zh_speaker="学习助手",
                en_speaker="Learning agent",
                zh_text=(
                    f"先确认目标「{runtime_state.current_target.label}」，再看当前阶段"
                    f"「{runtime_state.curriculum.current_stage}」。右侧只保留起点、下一检查点和记忆摘要。"
                ),
                en_text=(
                    f"Confirm the target, “{runtime_state.current_target.label},” then check the current stage,"
                    f" “{runtime_state.curriculum.current_stage}.” The right rail keeps only the baseline,"
                    " next checkpoint, and memory summaries."
                ),
            ),
        ),
        baseline=WorkspaceSummaryCard(
            zh_label="Compact baseline / 起点摘要",
            en_label="Compact baseline / 起点摘要",
            zh_value=runtime_state.baseline.placement_stage,
            en_value=runtime_state.baseline.placement_stage,
            zh_body=runtime_state.baseline.diagnostic_notes[0],
            en_body="Baseline stays diagnostic and separate from curriculum scoring.",
        ),
        next_checkpoint=WorkspaceSummaryCard(
            zh_label="Next checkpoint / 下一检查点",
            en_label="Next checkpoint / 下一检查点",
            zh_value=runtime_state.curriculum.checkpoint_state,
            en_value=runtime_state.curriculum.checkpoint_state,
            zh_body=runtime_state.curriculum.next_action,
            en_body="Checkpoint, review, and remediation live in the learning path view.",
        ),
        learning_memory=WorkspaceSummaryCard(
            zh_label="Learning memory summary / 学习记忆摘要",
            en_label="Learning memory summary / 学习记忆摘要",
            zh_value=runtime_state.memory.validation_state,
            en_value=runtime_state.memory.validation_state,
            zh_body=runtime_state.memory.long_term_summary[0],
            en_body=runtime_state.memory.long_term_summary[0],
        ),
        composer_zh="输入问题，继续对话",
        composer_en="Ask a question to continue the dialogue",
    )


def _build_default_path_snapshot() -> WorkspacePathSnapshot:
    runtime_state = _build_workspace_runtime_state()
    curriculum = runtime_state.curriculum
    stage_progression = curriculum.execution.stage_progression
    stage_objectives = {
        "Foundation": "cover prerequisites and stabilize the learner's starting point",
        "Core": "build the central concepts and core procedures",
        "Application": "transfer the target into novel or slightly altered contexts",
        "Reinforcement": "stabilize recall, reduce errors, and strengthen automaticity",
        "Review": "maintain the target with lightweight review and retention checks",
    }
    stages = tuple(
        WorkspacePathStageCard(
            stage_name=stage.stage_name,
            stage_label=stage.stage_name,
            order=stage.order,
            stage_status=stage.stage_status,
            objective=stage_objectives[stage.stage_name],
            checkpoint_id=stage.checkpoint_plan.checkpoint_id,
            checkpoint_status=stage.checkpoint_status,
            checkpoint_action=stage.checkpoint_execution.next_action,
            review_probe_id=stage.review_plan.review_probe_id,
            review_status=stage.review_status,
            remediation_status=stage.remediation_status,
            remediation_before_rollback=stage.checkpoint_plan.remediation_before_rollback,
            rollback_order=stage.checkpoint_execution.rollback_order,
            remediation_steps=stage.checkpoint_plan.remediation_steps,
            continue_link=f"/?view=home&stage={stage.stage_name}",
            stage_note=(
                "This node is read-only and only points back to the conversation surface."
            ),
        )
        for stage in stage_progression
    )
    version_history = tuple(
        WorkspacePathVersionCard(
            version_id=version.version_id,
            status=version.status,
            target_label=version.target_label,
        )
        for version in curriculum.version_chain
    )
    return WorkspacePathSnapshot(
        curriculum_id=curriculum.curriculum_id,
        lifecycle_state=curriculum.lifecycle_state,
        current_stage=curriculum.current_stage,
        curriculum_progression=curriculum.execution.curriculum_progression,
        checkpoint_state=curriculum.checkpoint_state,
        review_state=curriculum.review_state,
        remediation_state=curriculum.execution.remediation_status,
        version_history_note="Curriculum lifecycle state stays separate from version history.",
        stages=stages,
        version_history=version_history,
    )


def _build_default_materials_snapshot() -> MaterialsLibrarySnapshot:
    runtime_state = _build_workspace_runtime_state()
    source_materials = runtime_state.provenance.source_materials
    contribution_records = runtime_state.provenance.contribution_records

    def _state_for_material(source_material_id: str) -> tuple[str, str]:
        related_records = tuple(
            record for record in contribution_records if record.source_material_id == source_material_id
        )
        if not related_records:
            return "none", "clear"
        detach_state = related_records[-1].detach_state
        recompute_state = "recompute pending" if any(record.detach_state == "recompute_pending" for record in related_records) else "clear"
        return detach_state, recompute_state

    def _confidence_for_material(source_material_id: str) -> str:
        related_records = tuple(
            record for record in contribution_records if record.source_material_id == source_material_id
        )
        if not related_records:
            return "—"
        latest_record = related_records[-1]
        return f"{latest_record.confidence:.2f}"

    material_cards = []
    for material in source_materials:
        related_records = tuple(
            record for record in contribution_records if record.source_material_id == material.source_material_id
        )
        detach_state, recompute_state = _state_for_material(material.source_material_id)
        processing_steps = (
            MaterialsProcessingStep(label="Raw", value=material.ingest_status, state="complete"),
            MaterialsProcessingStep(label="Draft", value=f"{len(related_records)} contribution(s)", state="active" if related_records else "idle"),
            MaterialsProcessingStep(label="Canonical", value="not asserted in UI", state="guarded"),
        )
        material_cards.append(
            MaterialsSourceCard(
                source_material_id=material.source_material_id,
                source_type=material.source_type,
                ingest_status=material.ingest_status,
                origin_uri=material.origin_uri,
                authorization_scope=material.authorization_scope,
                processing_steps=processing_steps,
                contribution_ids=tuple(record.contribution_id for record in related_records),
                confidence=_confidence_for_material(material.source_material_id),
                detach_state=detach_state,
                recompute_state=recompute_state,
                summary_note="Read-only snapshot; canonical truth remains in owning modules.",
            )
        )

    contribution_cards = tuple(
        MaterialsContributionCard(
            contribution_id=record.contribution_id,
            source_material_id=record.source_material_id,
            plugin_id=record.plugin_id,
            plugin_version=record.plugin_version,
            version=str(record.version),
            confidence=f"{record.confidence:.2f}",
            detach_state=record.detach_state,
            transformation_lineage=record.transformation_lineage,
            derived_entry_ids=record.derived_entry_ids,
            provenance_note="Detached and recompute states stay visible without exposing the full graph.",
        )
        for record in contribution_records
    )

    confidence_values = [record.confidence for record in contribution_records]
    confidence_average = sum(confidence_values) / len(confidence_values) if confidence_values else 0.0
    confidence_range = (
        f"{min(confidence_values):.2f} - {max(confidence_values):.2f}" if confidence_values else "—"
    )
    provenance_summary = MaterialsProvenanceSnapshot(
        supported_source_types=SUPPORTED_SOURCE_TYPES,
        source_material_count=len(source_materials),
        contribution_count=len(contribution_records),
        average_confidence=f"{confidence_average:.2f}" if confidence_values else "—",
        confidence_range=confidence_range,
        attached_count=runtime_state.provenance.attached_count,
        detached_count=runtime_state.provenance.detached_count,
        recompute_pending_count=runtime_state.provenance.recompute_pending_count,
        latest_operation=runtime_state.provenance.latest_operation,
        updated_at=runtime_state.provenance.updated_at.strftime("%Y-%m-%d %H:%M UTC"),
    )

    return MaterialsLibrarySnapshot(
        supported_source_types=SUPPORTED_SOURCE_TYPES,
        source_materials=tuple(material_cards),
        contribution_records=contribution_cards,
        provenance_summary=provenance_summary,
    )


def _build_default_history_snapshot() -> WorkspaceHistorySnapshot:
    runtime_state = _build_workspace_runtime_state()
    audit_report = runtime_state.evaluation.audit_report
    revision_records = tuple(
        WorkspaceHistoryRevisionCard(
            revision_id=record.revision_id,
            mode=record.mode,
            state=record.state,
            from_label=record.from_label,
            to_label=record.to_label,
            rationale=record.rationale,
            created_at=record.created_at.strftime("%Y-%m-%d %H:%M UTC"),
        )
        for record in runtime_state.target_revision.revision_history
    )
    version_history = tuple(
        WorkspaceHistoryVersionCard(
            version_id=version.version_id,
            status=version.status,
            revision_mode=version.revision_mode,
            parent_version_id=version.parent_version_id,
            target_label=version.target_label,
            note=version.note,
        )
        for version in runtime_state.curriculum.version_chain
    )
    runtime_event_counts = Counter(event.event_type.split(".")[0] for event in runtime_state.event_log.entries)
    runtime_severity_counts = Counter(event.severity for event in runtime_state.event_log.entries)
    latest_event = runtime_state.event_log.latest()
    latest_runtime_event = WorkspaceHistoryEventCard(
        event_type=latest_event.event_type if latest_event else "none",
        severity=latest_event.severity if latest_event else "none",
        title=latest_event.title if latest_event else "No events recorded",
        summary=latest_event.summary if latest_event else "The runtime event log is empty.",
        occurred_at=latest_event.occurred_at.strftime("%Y-%m-%d %H:%M UTC") if latest_event else "—",
    )
    overall_score = sum(audit_report.dimension_scores.values()) / len(audit_report.dimension_scores)
    dimension_scores = tuple(
        sorted((name, f"{score:.2f}") for name, score in audit_report.dimension_scores.items())
    )
    return WorkspaceHistorySnapshot(
        revision_mode=runtime_state.target_revision.revision_mode,
        revision_chain_note=runtime_state.target_revision.revision_chain_note,
        revision_records=revision_records,
        curriculum_id=runtime_state.curriculum.curriculum_id,
        lifecycle_state=runtime_state.curriculum.lifecycle_state,
        version_history_note="Curriculum lifecycle state stays separate from version history.",
        version_history=version_history,
        runtime_event_total=len(runtime_state.event_log.entries),
        runtime_event_severities=tuple(sorted(runtime_severity_counts.items())),
        runtime_event_types=tuple(sorted(runtime_event_counts.items())),
        latest_runtime_event=latest_runtime_event,
        release_gate_passed=audit_report.release_gate_passed,
        hardening_status=audit_report.hardening_status,
        failure_reason=audit_report.failure_reason,
        overall_score=f"{overall_score:.2f}",
        dimension_scores=dimension_scores,
        trace_replay_count=audit_report.trace_replay.runtime_event_count,
        provenance_record_count=audit_report.trace_replay.provenance_record_count,
        replay_order=audit_report.trace_replay.replay_order,
        trace_version_history_count=audit_report.trace_replay.version_history_count,
        trace_latest_version_id=audit_report.trace_replay.latest_version_id,
    )


def _build_default_settings_snapshot() -> WorkspaceSettingsSnapshot:
    runtime_policy = LEARNING_RUNTIME_POLICY
    retention_matrix = RetentionMatrix.default()
    return WorkspaceSettingsSnapshot(
        active_lang="zh",
        language_note="Chinese / English interface switching stays inside the auxiliary view boundary.",
        import_export_note="Import / export management remains an entry point rather than a full workflow.",
        memory_note="Learning-memory management shows the current state and retention posture without mutating entries.",
        lifecycle_note="Data lifecycle is summarized by surface, retention action, and history preservation rule.",
        policy_note="Runtime policy keeps frozen defaults visible, including thresholds and token budgets.",
        retention_rows=tuple(
            (
                rule.data_class.value.replace("_", " "),
                rule.surface.value,
                rule.default_action.value,
                rule.tombstone_scope.value,
                "preserve" if rule.preserve_history else "discard",
            )
            for rule in retention_matrix.rules
        ),
        memory_policy_rows=(
            (
                "short-term TTL",
                f"{runtime_policy.memory.short_term_ttl_hours}h",
            ),
            (
                "clarification candidate TTL",
                f"{runtime_policy.memory.clarification_candidate_ttl_hours}h",
            ),
            (
                "draft soft-decay",
                f"{runtime_policy.memory.draft_soft_decay_days}d",
            ),
            (
                "long-term soft-decay",
                f"{runtime_policy.memory.long_term_soft_decay_days}d",
            ),
            (
                "promotion validation",
                f"{runtime_policy.memory.validation_count_for_promotion} validations",
            ),
        ),
        token_budget_rows=tuple(
            (step, f"{max_tokens} tokens")
            for step, max_tokens in runtime_policy.token_budget_summary().items()
        ),
        review_cadence_rows=tuple(
            (stage, f"{runtime_policy.review_cadence_days_for_stage(stage)} day(s)")
            for stage in ("Foundation", "Core", "Application", "Reinforcement", "Review")
        ),
        checkpoint_rows=(
            ("coverage", f"{runtime_policy.checkpoint.coverage_threshold:.2f}"),
            ("understanding", f"{runtime_policy.checkpoint.understanding_threshold:.2f}"),
            ("application", f"{runtime_policy.checkpoint.application_threshold:.2f}"),
            ("rollback order", runtime_policy.checkpoint.rollback_order),
        ),
    )


def _build_workspace_runtime_state():
    return build_mock_runtime_state()


@dataclass(frozen=True)
class WorkspaceRuntimeStatusSnapshot:
    conversation_id: str | None = None
    runtime_status: str = "idle"
    provider_mode: str = "unknown"
    provider_status: str = "unknown"
    provider_summary: str = "Provider status has not been checked yet."
    degraded: bool = False


@dataclass(frozen=True)
class WorkspaceShellSnapshot:
    default_view: str = "home"
    default_lang: str = "zh"
    available_views: tuple[str, ...] = _VIEW_ORDER
    available_languages: tuple[str, ...] = _LANG_ORDER
    read_only: bool = True
    home: WorkspaceHomeSnapshot = field(default_factory=_build_default_home_snapshot)
    path: WorkspacePathSnapshot = field(default_factory=_build_default_path_snapshot)
    materials: MaterialsLibrarySnapshot = field(default_factory=_build_default_materials_snapshot)
    history: WorkspaceHistorySnapshot = field(default_factory=_build_default_history_snapshot)
    settings: WorkspaceSettingsSnapshot = field(default_factory=_build_default_settings_snapshot)
    runtime_status: WorkspaceRuntimeStatusSnapshot = field(default_factory=WorkspaceRuntimeStatusSnapshot)


_VIEW_COPY = {
    "home": WorkspaceViewCopy(
        zh_title="学习工作台",
        en_title="Learning Workspace",
        zh_kicker="默认首页 / Default home",
        en_kicker="Default home / 默认首页",
        zh_description="这里只保留工作台壳层和后续导航入口，详细内容会在后续 issue 填充。",
        en_description="Only the shell and navigation live here; the detailed home content arrives in a later issue.",
    ),
    "materials": WorkspaceViewCopy(
        zh_title="资料库",
        en_title="Materials Library",
        zh_kicker="独立视图 / Independent view",
        en_kicker="Independent view / 独立视图",
        zh_description="资料库是独立视图，显示来源材料、处理状态、贡献记录和紧凑 provenance 摘要，但不展开深 provenance graph。",
        en_description="The library is an independent view that shows source materials, processing state, contribution records, and a compact provenance summary without opening a deep graph.",
    ),
    "path": WorkspaceViewCopy(
        zh_title="学习路径",
        en_title="Learning Path",
        zh_kicker="独立视图 / Independent view",
        en_kicker="Independent view / 独立视图",
        zh_description="学习路径是独立视图，显示五阶段路径、当前阶段、检查点、复习、补救和返回对话的入口。",
        en_description="The learning path is an independent view that shows the five-stage path, the current stage, checkpoint, review, remediation, and entry points back to conversation.",
    ),
    "history": WorkspaceViewCopy(
        zh_title="历史",
        en_title="History",
        zh_kicker="辅助视图 / Auxiliary view",
        en_kicker="Auxiliary view / 辅助视图",
        zh_description="历史页显示目标修订、课程版本、runtime 事件摘要和评估 / 发布门禁摘要，详细审计与完整 replay 默认折叠。",
        en_description="The history page shows target revisions, curriculum versions, runtime event summaries, and evaluation / release-gate summaries, while detailed audit and full replay stay collapsed by default.",
    ),
    "settings": WorkspaceViewCopy(
        zh_title="设置",
        en_title="Settings",
        zh_kicker="辅助视图 / Auxiliary view",
        en_kicker="Auxiliary view / 辅助视图",
        zh_description="设置页显示中文 / English 切换、导入导出入口、学习记忆管理入口、数据生命周期 / 保留摘要和 runtime 策略 / token budget 摘要。",
        en_description="The settings page shows Chinese / English switching, import/export entry points, learning-memory management, data lifecycle / retention summaries, and runtime policy / token budget summaries.",
    ),
}


def _pick_view(raw_view: str | None) -> str:
    if raw_view in _VIEW_COPY:
        return raw_view
    return "home"


def _pick_lang(raw_lang: str | None) -> str:
    if raw_lang in _LANG_ORDER:
        return raw_lang
    return "zh"


def _label_pair(lang: str, zh: str, en: str) -> tuple[str, str]:
    if lang == "en":
        return en, zh
    return zh, en


def _build_url(*, view: str, lang: str) -> str:
    return "/?" + urlencode({"view": view, "lang": lang})


def _render_nav_item(view: str, lang: str, active_view: str) -> str:
    copy = _VIEW_COPY[view]
    primary, secondary = _label_pair(lang, copy.zh_title, copy.en_title)
    active = "true" if view == active_view else "false"
    return f"""
      <a class="nav-item{' is-active' if view == active_view else ''}" href="{escape(_build_url(view=view, lang=lang))}" data-view="{escape(view)}" aria-current="{'page' if view == active_view else 'false'}">
        <span class="nav-copy">
          <strong>{escape(primary)}</strong>
          <small>{escape(secondary)}</small>
        </span>
        <span class="nav-mark" aria-hidden="true">{escape('•' if view == active_view else '·')}</span>
      </a>
    """


def _render_language_toggle(lang: str, current_view: str) -> str:
    primary_label = "active" if lang == "zh" else ""
    secondary_label = "active" if lang == "en" else ""
    return f"""
      <div class="language-toggle" aria-label="Language switch">
        <a class="lang-pill {primary_label}" href="{escape(_build_url(view=current_view, lang='zh'))}" data-lang="zh">中文</a>
        <a class="lang-pill {secondary_label}" href="{escape(_build_url(view=current_view, lang='en'))}" data-lang="en">EN</a>
      </div>
    """


def _render_chat_message(turn: WorkspaceConversationTurn, lang: str) -> str:
    speaker, text = _label_pair(lang, turn.zh_speaker, turn.en_speaker)
    body = _label_pair(lang, turn.zh_text, turn.en_text)[0]
    return f"""
      <article class="chat-bubble {escape(turn.role)}">
        <div class="chat-speaker">{escape(speaker)}</div>
        <div class="chat-body">{escape(body)}</div>
      </article>
    """


def _render_runtime_summary(status: WorkspaceRuntimeStatusSnapshot, lang: str) -> str:
    runtime_label = "Runtime" if lang == "en" else "运行状态"
    provider_label = "Provider" if lang == "en" else "Provider"
    conversation_label = "Conversation" if lang == "en" else "Conversation"
    return f"""
      <article class="summary-card runtime-summary" data-runtime-summary>
        <span>{escape(runtime_label)}</span>
        <strong data-runtime-state>{escape(status.runtime_status)}</strong>
        <p data-provider-summary>{escape(status.provider_summary)}</p>
        <p>
          <span>{escape(provider_label)}: </span><code data-provider-mode>{escape(status.provider_mode)}</code>
          <span> / </span><code data-provider-status>{escape(status.provider_status)}</code>
        </p>
        <p>{escape(conversation_label)}: <code data-conversation-id-value>{escape(status.conversation_id or "local-conversation")}</code></p>
      </article>
    """


def _render_summary_card(card: WorkspaceSummaryCard, lang: str) -> str:
    label, _ = _label_pair(lang, card.zh_label, card.en_label)
    value, _ = _label_pair(lang, card.zh_value, card.en_value)
    body, _ = _label_pair(lang, card.zh_body, card.en_body)
    return f"""
      <article class="summary-card">
        <span>{escape(label)}</span>
        <strong>{escape(value)}</strong>
        <p>{escape(body)}</p>
      </article>
    """


def _render_path_stage_card(card: WorkspacePathStageCard, lang: str) -> str:
    current_stage_label = "Current stage" if lang == "en" else "当前阶段"
    completed_label = "Completed" if lang == "en" else "已完成"
    upcoming_label = "Upcoming" if lang == "en" else "待进入"
    status_label = {
        "current": current_stage_label,
        "completed": completed_label,
        "upcoming": upcoming_label,
    }.get(card.stage_status, card.stage_status)
    action_label = "Continue conversation" if lang == "en" else "继续对话"
    checkpoint_label = "Checkpoint" if lang == "en" else "检查点"
    review_label = "Review" if lang == "en" else "复习"
    remediation_label = "Remediation" if lang == "en" else "补救"
    rollback_label = "Rollback order" if lang == "en" else "回退顺序"
    remediation_note = (
        "Remediation happens before rollback."
        if lang == "en"
        else "补救先于回退。"
    )
    stage_note = (
        "This node is read-only and only points back to the conversation surface."
        if lang == "en"
        else "该节点只读，只返回对话表面。"
    )
    remediation_steps = " → ".join(card.remediation_steps)
    return f"""
      <article class="path-node {'is-current' if card.stage_status == 'current' else ''}" data-stage-name="{escape(card.stage_name)}" aria-current="{'step' if card.stage_status == 'current' else 'false'}">
        <div class="path-node-head">
          <div>
            <p class="card-kicker">{escape(f"{card.order}. {card.stage_label}")}</p>
            <h3>{escape(card.stage_name)}</h3>
          </div>
          <span class="path-node-badge">{escape(status_label)}</span>
        </div>
        <p class="path-node-objective">{escape(card.objective)}</p>
        <div class="path-node-grid">
          <div class="path-node-field">
            <span>{escape(checkpoint_label)}</span>
            <strong>{escape(card.checkpoint_id)}</strong>
            <small>{escape(card.checkpoint_status)}</small>
            <small>{escape(card.checkpoint_action)}</small>
          </div>
          <div class="path-node-field">
            <span>{escape(review_label)}</span>
            <strong>{escape(card.review_probe_id)}</strong>
            <small>{escape(card.review_status)}</small>
          </div>
          <div class="path-node-field">
            <span>{escape(remediation_label)}</span>
            <strong>{escape(card.remediation_status)}</strong>
            <small>{escape(remediation_note)}</small>
            <small>{escape(remediation_steps)}</small>
          </div>
        </div>
        <div class="path-node-foot">
          <div class="path-node-order">
            <span>{escape(rollback_label)}</span>
            <strong>{escape(card.rollback_order)}</strong>
            <small>{escape("Remediation required before rollback" if card.remediation_before_rollback else "Rollback can proceed")}</small>
          </div>
          <a class="path-node-action" href="{escape(card.continue_link + '&lang=' + lang + '#composer')}" data-action="continue-conversation">{escape(action_label)}</a>
        </div>
        <p class="path-node-note">{escape(stage_note)}</p>
      </article>
    """


def _render_path_version_item(version_entry: WorkspacePathVersionCard) -> str:
    return f"""
      <article class="path-version-card">
        <div class="path-version-head">
          <strong>{escape(version_entry.version_id)}</strong>
          <span class="path-version-badge">{escape(version_entry.status)}</span>
        </div>
        <p>{escape(version_entry.target_label)}</p>
      </article>
    """


def _render_learning_path_view(path: WorkspacePathSnapshot, lang: str) -> str:
    lifecycle_label = "Curriculum lifecycle state" if lang == "en" else "课程生命周期状态"
    version_label = "Version history" if lang == "en" else "版本历史"
    path_label = "Five-stage path" if lang == "en" else "五阶段路径"
    version_history_note = (
        "Curriculum lifecycle state stays separate from version history."
        if lang == "en"
        else "课程生命周期状态与版本历史分开显示。"
    )
    path_note = (
        "The path is read-only. It reads the runtime snapshot and routes the learner back into conversation."
        if lang == "en"
        else "路径页只读。它读取 runtime 快照，并把学习者带回对话。"
    )
    summary_cards = f"""
      <section class="path-summary">
        <article class="path-summary-card">
          <span>{escape(lifecycle_label)}</span>
          <strong>{escape(path.lifecycle_state)}</strong>
          <p>{escape(version_history_note)}</p>
        </article>
        <article class="path-summary-card">
          <span>{escape("Current stage" if lang == "en" else "当前阶段")}</span>
          <strong>{escape(path.current_stage)}</strong>
          <p>{escape(path.curriculum_progression)}</p>
        </article>
        <article class="path-summary-card">
          <span>{escape("Checkpoint state" if lang == "en" else "检查点状态")}</span>
          <strong>{escape(path.checkpoint_state)}</strong>
          <p>{escape("Checkpoint failure routes to remediation before rollback." if lang == "en" else "检查点失败先进入补救，再考虑回退。")}</p>
        </article>
        <article class="path-summary-card">
          <span>{escape("Review state" if lang == "en" else "复习状态")}</span>
          <strong>{escape(path.review_state)}</strong>
          <p>{escape(path.remediation_state)}</p>
        </article>
      </section>
    """
    stages = "".join(_render_path_stage_card(card, lang) for card in path.stages)
    versions = "".join(_render_path_version_item(version) for version in path.version_history)
    return f"""
      <div class="path-layout">
        <section class="path-hero">
          <div>
            <p class="kicker">{escape(path_label)}</p>
            <h3>{escape("Learning path overview" if lang == "en" else "学习路径总览")}</h3>
            <p class="hero-copy">{escape(path_note)}</p>
          </div>
          <div class="hero-stats">
            <article class="hero-stat">
              <span>{escape("Curriculum ID" if lang == "en" else "课程 ID")}</span>
              <strong>{escape(path.curriculum_id)}</strong>
            </article>
            <article class="hero-stat">
              <span>{escape("Remediation before rollback" if lang == "en" else "回退前补救")}</span>
              <strong>{escape("Enabled" if path.stages[0].remediation_before_rollback else "Disabled")}</strong>
              <p>{escape("Rollback stays locked until remediation succeeds." if lang == "en" else "补救成功前，回退保持锁定。")}</p>
            </article>
          </div>
        </section>
        {summary_cards}
        <section class="path-section">
          <div class="section-head">
            <p class="kicker">{escape(path_label)}</p>
            <span class="section-chip">{escape("Current stage clearly highlighted" if lang == "en" else "当前阶段高亮显示")}</span>
          </div>
          <div class="path-board">
            {stages}
          </div>
        </section>
        <section class="path-section">
          <div class="section-head">
            <p class="kicker">{escape(version_label)}</p>
            <span class="section-chip">{escape("Separate from lifecycle" if lang == "en" else "与生命周期分开")}</span>
          </div>
          <div class="path-version-grid">
            {versions}
          </div>
        </section>
      </div>
    """


def _render_support_type_chips(lang: str, supported_source_types: tuple[str, ...]) -> str:
    labels = {
        "pdf": "PDF",
        "image": "image",
        "scan": "scan",
        "url": "URL",
    }
    chips = "".join(
        f'<span class="type-chip">{escape(labels.get(source_type, source_type))}</span>'
        for source_type in supported_source_types
    )
    return f'<div class="type-chip-list" aria-label="{escape("Supported source types" if lang == "en" else "支持来源类型")}">{chips}</div>'


def _display_source_type(source_type: str) -> str:
    return {
        "pdf": "PDF",
        "image": "image",
        "scan": "scan",
        "url": "URL",
    }.get(source_type, source_type)


def _render_material_source_card(card: MaterialsSourceCard, lang: str) -> str:
    source_label = "Source material" if lang == "en" else "来源材料"
    source_type_label = "Source type" if lang == "en" else "来源类型"
    ingest_label = "Ingest status" if lang == "en" else "接入状态"
    origin_label = "Origin URI" if lang == "en" else "来源 URI"
    auth_label = "Authorization scope" if lang == "en" else "授权范围"
    processing_label = "Processing state" if lang == "en" else "处理状态"
    provenance_label = "Provenance summary" if lang == "en" else "Provenance 摘要"
    contribution_label = "Contribution records" if lang == "en" else "贡献记录"
    processing_steps = "".join(
        f"""
          <div class="pipeline-step {escape(step.state)}">
            <span>{escape(step.label)}</span>
            <strong>{escape(step.value)}</strong>
          </div>
        """
        for step in card.processing_steps
    )
    authorization_scope = "".join(f'<span class="scope-chip">{escape(scope)}</span>' for scope in card.authorization_scope)
    contribution_ids = "".join(
        f'<span class="mini-chip">{escape(contribution_id)}</span>' for contribution_id in card.contribution_ids
    ) or f'<span class="empty-chip">{escape("No contribution records" if lang == "en" else "暂无贡献记录")}</span>'
    return f"""
      <article class="material-card" data-source-id="{escape(card.source_material_id)}">
        <div class="material-card-head">
          <div>
            <p class="card-kicker">{escape(source_label)}</p>
            <h3>{escape(card.source_material_id)}</h3>
          </div>
          <div class="card-badges">
            <span class="card-badge">{escape(_display_source_type(card.source_type))}</span>
            <span class="card-badge">{escape(card.ingest_status)}</span>
          </div>
        </div>
        <div class="material-fields">
          <div class="material-field">
            <span>{escape(source_type_label)}</span>
            <strong>{escape(_display_source_type(card.source_type))}</strong>
          </div>
          <div class="material-field">
            <span>{escape(ingest_label)}</span>
            <strong>{escape(card.ingest_status)}</strong>
          </div>
          <div class="material-field material-field-wide">
            <span>{escape(origin_label)}</span>
            <strong>{escape(card.origin_uri)}</strong>
          </div>
          <div class="material-field material-field-wide">
            <span>{escape(auth_label)}</span>
            <div class="chip-row">{authorization_scope}</div>
          </div>
        </div>
        <div class="material-section">
          <div class="section-label">{escape(processing_label)}</div>
          <div class="pipeline">{processing_steps}</div>
          <p class="section-note">{escape(card.summary_note)}</p>
        </div>
        <div class="material-section">
          <div class="section-label">{escape(provenance_label)}</div>
          <div class="provenance-strip">
            <span class="metric-pill">{escape("Confidence " + card.confidence)}</span>
            <span class="metric-pill">{escape("Detach " + card.detach_state)}</span>
            <span class="metric-pill">{escape("Recompute " + card.recompute_state)}</span>
          </div>
          <div class="material-mini-list" aria-label="{escape(contribution_label)}">
            {contribution_ids}
          </div>
        </div>
      </article>
    """


def _render_material_contribution_record(card: MaterialsContributionCard, lang: str) -> str:
    detached_label = "detached" if lang == "en" else "已分离"
    recompute_label = "recompute pending" if lang == "en" else "待重算"
    return f"""
      <article class="contribution-card" data-contribution-id="{escape(card.contribution_id)}">
        <div class="contribution-head">
          <strong>{escape(card.contribution_id)}</strong>
          <div class="card-badges">
            <span class="card-badge">{escape(card.plugin_id)}</span>
            <span class="card-badge">{escape(card.version)}</span>
          </div>
        </div>
        <div class="contribution-lines">
          <span>{escape(card.source_material_id)}</span>
          <span>{escape("Confidence " + card.confidence)}</span>
          <span>{escape("Detach " + card.detach_state)}</span>
        </div>
        <div class="contribution-lines muted">
          <span>{escape("Lineage: " + " -> ".join(card.transformation_lineage))}</span>
          <span>{escape("Derived: " + ", ".join(card.derived_entry_ids))}</span>
          <span>{escape("State: " + (detached_label if card.detach_state == "detached" else recompute_label if card.detach_state == "recompute_pending" else ("attached" if lang == "en" else "已接入")))}</span>
        </div>
        <p class="section-note">{escape(card.provenance_note)}</p>
      </article>
    """


def _render_materials_view(materials: MaterialsLibrarySnapshot, lang: str) -> str:
    source_cards = "".join(_render_material_source_card(card, lang) for card in materials.source_materials)
    contribution_cards = "".join(
        _render_material_contribution_record(card, lang) for card in materials.contribution_records
    )
    summary = materials.provenance_summary
    summary_label = "Compact provenance summary" if lang == "en" else "紧凑 provenance 摘要"
    supported_label = "Supported source types" if lang == "en" else "支持来源类型"
    provenance_note = (
        "Read-only runtime snapshot; no deep graph or canonical truth decision lives here."
        if lang == "en"
        else "只读 runtime 快照；这里不展示深 provenance graph，也不做 canonical truth 判断。"
    )
    return f"""
      <div class="materials-layout">
        <section class="materials-hero">
          <div>
            <p class="kicker">{escape(summary_label)}</p>
            <h3>{escape("Source material library" if lang == "en" else "资料库概览")}</h3>
            <p class="hero-copy">{escape(provenance_note)}</p>
          </div>
          <div class="hero-stats">
            <article class="hero-stat">
              <span>{escape(supported_label)}</span>
              {_render_support_type_chips(lang, summary.supported_source_types)}
            </article>
            <article class="hero-stat">
              <span>{escape("Material / contribution counts" if lang == "en" else "材料 / 贡献数量")}</span>
              <strong>{escape(f"{summary.source_material_count} materials · {summary.contribution_count} contributions")}</strong>
            </article>
            <article class="hero-stat">
              <span>{escape("Provenance state" if lang == "en" else "Provenance 状态")}</span>
              <strong>{escape(f"Attached {summary.attached_count} · Detached {summary.detached_count} · Recompute {summary.recompute_pending_count}")}</strong>
              <p>{escape(f"Confidence {summary.average_confidence} ({summary.confidence_range})")}</p>
              <p>{escape(f"Latest operation: {summary.latest_operation} · Updated {summary.updated_at}")}</p>
            </article>
          </div>
        </section>

        <section class="materials-section">
          <div class="section-head">
            <p class="kicker">{escape("Source material list" if lang == "en" else "来源材料列表")}</p>
            <span class="section-chip">{escape("Raw -> Draft -> Canonical")}</span>
          </div>
          <div class="materials-grid">
            {source_cards}
          </div>
        </section>

        <section class="materials-section">
          <div class="section-head">
            <p class="kicker">{escape("Contribution records" if lang == "en" else "贡献记录")}</p>
            <span class="section-chip">{escape("Compact list")}</span>
          </div>
          <div class="contribution-grid">
            {contribution_cards}
          </div>
        </section>
      </div>
    """


def _render_history_revision_card(card: WorkspaceHistoryRevisionCard, lang: str) -> str:
    from_label = "From" if lang == "en" else "从"
    to_label = "To" if lang == "en" else "到"
    mode_label = "Mode" if lang == "en" else "模式"
    state_label = "State" if lang == "en" else "状态"
    return f"""
      <article class="history-card">
        <div class="history-card-head">
          <strong>{escape(card.revision_id)}</strong>
          <div class="card-badges">
            <span class="card-badge">{escape(card.mode)}</span>
            <span class="card-badge">{escape(card.state)}</span>
          </div>
        </div>
        <div class="history-card-grid">
          <div class="history-card-field">
            <span>{escape(mode_label)}</span>
            <strong>{escape(card.mode)}</strong>
          </div>
          <div class="history-card-field">
            <span>{escape(state_label)}</span>
            <strong>{escape(card.state)}</strong>
          </div>
          <div class="history-card-field history-card-field-wide">
            <span>{escape(from_label)}</span>
            <strong>{escape(card.from_label)}</strong>
          </div>
          <div class="history-card-field history-card-field-wide">
            <span>{escape(to_label)}</span>
            <strong>{escape(card.to_label)}</strong>
          </div>
        </div>
        <p class="section-note">{escape(card.rationale)}</p>
        <p class="history-card-foot">{escape(card.created_at)}</p>
      </article>
    """


def _render_history_version_card(card: WorkspaceHistoryVersionCard, lang: str) -> str:
    parent_label = "Parent" if lang == "en" else "父版本"
    mode_label = "Revision mode" if lang == "en" else "修订模式"
    return f"""
      <article class="history-card">
        <div class="history-card-head">
          <strong>{escape(card.version_id)}</strong>
          <span class="card-badge">{escape(card.status)}</span>
        </div>
        <div class="history-card-grid">
          <div class="history-card-field">
            <span>{escape(mode_label)}</span>
            <strong>{escape(card.revision_mode or "—")}</strong>
          </div>
          <div class="history-card-field">
            <span>{escape(parent_label)}</span>
            <strong>{escape(card.parent_version_id or "—")}</strong>
          </div>
          <div class="history-card-field history-card-field-wide">
            <span>{escape("Target" if lang == "en" else "目标")}</span>
            <strong>{escape(card.target_label)}</strong>
          </div>
        </div>
        <p class="section-note">{escape(card.note)}</p>
      </article>
    """


def _render_history_event_summary(history: WorkspaceHistorySnapshot, lang: str) -> str:
    severity_chips = "".join(
        f'<span class="metric-pill">{escape(f"{severity}: {count}")}</span>'
        for severity, count in history.runtime_event_severities
    )
    type_chips = "".join(
        f'<span class="metric-pill">{escape(f"{event_type}: {count}")}</span>'
        for event_type, count in history.runtime_event_types
    )
    latest = history.latest_runtime_event
    return f"""
      <section class="summary-strip">
        <article class="summary-card">
          <span>{escape("Runtime event total" if lang == "en" else "Runtime 事件总数")}</span>
          <strong>{escape(str(history.runtime_event_total))}</strong>
          <p>{escape("Append-only summary, not a full event log." if lang == "en" else "只展示追加式摘要，不展开完整事件日志。")}</p>
        </article>
        <article class="summary-card">
          <span>{escape("Latest event" if lang == "en" else "最新事件")}</span>
          <strong>{escape(latest.title)}</strong>
          <p>{escape(latest.summary)}</p>
          <p>{escape(f"{latest.event_type} · {latest.severity} · {latest.occurred_at}")}</p>
        </article>
        <article class="summary-card">
          <span>{escape("Event mix" if lang == "en" else "事件构成")}</span>
          <div class="chip-row">{severity_chips}</div>
          <div class="chip-row">{type_chips}</div>
        </article>
      </section>
    """


def _render_history_details(history: WorkspaceHistorySnapshot, lang: str) -> str:
    audit_header = "Detailed audit" if lang == "en" else "详细审计"
    trace_header = "Full trace replay" if lang == "en" else "完整 trace replay"
    trace_summary = "".join(
        f"<li>{escape(item)}</li>"
        for item in (
            f"runtime_event_count={history.trace_replay_count}",
            f"provenance_record_count={history.provenance_record_count}",
            f"version_history_count={history.trace_version_history_count}",
            f"latest_version_id={history.trace_latest_version_id or '—'}",
        )
    )
    replay_order = "".join(f"<li>{escape(step)}</li>" for step in history.replay_order)
    dimension_scores = "".join(
        f'<span class="metric-pill">{escape(f"{name}: {score}")}</span>'
        for name, score in history.dimension_scores
    )
    return f"""
      <details class="audit-details">
        <summary>{escape(audit_header)}</summary>
        <div class="details-body">
          <div class="details-grid">
            <article class="details-card">
              <span>{escape("Hardening status" if lang == "en" else "加固状态")}</span>
              <strong>{escape(history.hardening_status)}</strong>
              <p>{escape(history.failure_reason)}</p>
            </article>
            <article class="details-card">
              <span>{escape("Release gate" if lang == "en" else "发布门禁")}</span>
              <strong>{escape("passed" if history.release_gate_passed else "blocked")}</strong>
              <p>{escape(f"Overall score {history.overall_score}")}</p>
            </article>
            <article class="details-card">
              <span>{escape("Dimension scores" if lang == "en" else "维度分数")}</span>
              <div class="chip-row">{dimension_scores}</div>
            </article>
          </div>
        </div>
      </details>
      <details class="audit-details">
        <summary>{escape(trace_header)}</summary>
        <div class="details-body">
          <div class="details-grid">
            <article class="details-card">
              <span>{escape("Replay summary" if lang == "en" else "Replay 摘要")}</span>
              <ul class="details-list">{trace_summary}</ul>
            </article>
            <article class="details-card">
              <span>{escape("Replay order" if lang == "en" else "Replay 顺序")}</span>
              <ul class="details-list">{replay_order}</ul>
            </article>
          </div>
        </div>
      </details>
    """


def _render_history_view(history: WorkspaceHistorySnapshot, lang: str) -> str:
    revision_cards = "".join(_render_history_revision_card(card, lang) for card in history.revision_records)
    version_cards = "".join(_render_history_version_card(card, lang) for card in history.version_history)
    event_summary = _render_history_event_summary(history, lang)
    details = _render_history_details(history, lang)
    return f"""
      <div class="history-layout">
        <section class="history-hero">
          <div>
            <p class="kicker">{escape("Auxiliary history view" if lang == "en" else "辅助历史视图")}</p>
            <h3>{escape("History and release trace" if lang == "en" else "历史与发布追踪")}</h3>
            <p class="hero-copy">{escape(history.revision_chain_note)}</p>
          </div>
          <div class="hero-stats">
            <article class="hero-stat">
              <span>{escape("Target revisions" if lang == "en" else "目标修订")}</span>
              <strong>{escape(history.revision_mode)}</strong>
              <p>{escape(f"{len(history.revision_records)} record(s) preserved")}</p>
            </article>
            <article class="hero-stat">
              <span>{escape("Curriculum versions" if lang == "en" else "课程版本")}</span>
              <strong>{escape(history.lifecycle_state)}</strong>
              <p>{escape(history.version_history_note)}</p>
            </article>
            <article class="hero-stat">
              <span>{escape("Evaluation / release gate" if lang == "en" else "评估 / 发布门禁")}</span>
              <strong>{escape(history.hardening_status)}</strong>
              <p>{escape(f"Release gate {'passed' if history.release_gate_passed else 'blocked'} · score {history.overall_score}")}</p>
            </article>
          </div>
        </section>

        <section class="history-section">
          <div class="section-head">
            <p class="kicker">{escape("Target revision records" if lang == "en" else "目标修订记录")}</p>
            <span class="section-chip">{escape("Read-only snapshot")}</span>
          </div>
          <div class="history-grid">
            {revision_cards}
          </div>
        </section>

        <section class="history-section">
          <div class="section-head">
            <p class="kicker">{escape("Curriculum version history" if lang == "en" else "课程版本历史")}</p>
            <span class="section-chip">{escape("Lifecycle stays separate")}</span>
          </div>
          <div class="history-grid">
            {version_cards}
          </div>
        </section>

        <section class="history-section">
          <div class="section-head">
            <p class="kicker">{escape("Runtime event summary" if lang == "en" else "Runtime 事件摘要")}</p>
            <span class="section-chip">{escape("Summary only")}</span>
          </div>
          {event_summary}
        </section>

        <section class="history-section">
          <div class="section-head">
            <p class="kicker">{escape("Evaluation / release gate summary" if lang == "en" else "评估 / 发布门禁摘要")}</p>
            <span class="section-chip">{escape("Audit detail is collapsed by default" if lang == "en" else "审计细节默认折叠")}</span>
          </div>
          {details}
        </section>
      </div>
    """


def _render_settings_retention_row(row: tuple[str, str, str, str, str], lang: str) -> str:
    data_class, surface, default_action, tombstone_scope, history_rule = row
    return f"""
      <article class="settings-row">
        <div class="settings-row-head">
          <strong>{escape(data_class)}</strong>
          <span class="card-badge">{escape(surface)}</span>
        </div>
        <div class="settings-row-grid">
          <div class="settings-row-field">
            <span>{escape("Default" if lang == "en" else "默认动作")}</span>
            <strong>{escape(default_action)}</strong>
          </div>
          <div class="settings-row-field">
            <span>{escape("Tombstone" if lang == "en" else "墓碑范围")}</span>
            <strong>{escape(tombstone_scope)}</strong>
          </div>
          <div class="settings-row-field">
            <span>{escape("History" if lang == "en" else "历史规则")}</span>
            <strong>{escape(history_rule)}</strong>
          </div>
        </div>
      </article>
    """


def _render_settings_view(settings: WorkspaceSettingsSnapshot, lang: str) -> str:
    runtime_policy = LEARNING_RUNTIME_POLICY
    retention_rows = "".join(_render_settings_retention_row(row, lang) for row in settings.retention_rows)
    memory_rows = "".join(
        f"""
          <div class="settings-mini-row">
            <span>{escape(name)}</span>
            <strong>{escape(value)}</strong>
          </div>
        """
        for name, value in settings.memory_policy_rows
    )
    token_rows = "".join(
        f"""
          <div class="settings-mini-row">
            <span>{escape(name)}</span>
            <strong>{escape(value)}</strong>
          </div>
        """
        for name, value in settings.token_budget_rows
    )
    review_rows = "".join(
        f"""
          <div class="settings-mini-row">
            <span>{escape(stage)}</span>
            <strong>{escape(value)}</strong>
          </div>
        """
        for stage, value in settings.review_cadence_rows
    )
    checkpoint_rows = "".join(
        f"""
          <div class="settings-mini-row">
            <span>{escape(name)}</span>
            <strong>{escape(value)}</strong>
          </div>
        """
        for name, value in settings.checkpoint_rows
    )
    return f"""
      <div class="settings-layout">
        <section class="history-hero settings-hero">
          <div>
            <p class="kicker">{escape("Auxiliary settings view" if lang == "en" else "辅助设置视图")}</p>
            <h3>{escape("Language, memory, retention, and policy" if lang == "en" else "语言、记忆、保留与策略")}</h3>
            <p class="hero-copy">{escape(settings.language_note)}</p>
          </div>
          <div class="hero-stats">
            <article class="hero-stat">
              <span>{escape("Interface switch" if lang == "en" else "界面切换")}</span>
              {_render_language_toggle(lang, "settings")}
            </article>
            <article class="hero-stat">
              <span>{escape("Import / export" if lang == "en" else "导入 / 导出")}</span>
              <p>{escape(settings.import_export_note)}</p>
            </article>
            <article class="hero-stat">
              <span>{escape("Memory governance" if lang == "en" else "记忆治理")}</span>
              <p>{escape(settings.memory_note)}</p>
            </article>
          </div>
        </section>

        <section class="settings-section">
          <div class="section-head">
            <p class="kicker">{escape("Import / export management" if lang == "en" else "导入 / 导出管理")}</p>
            <span class="section-chip">{escape("Entry points only")}</span>
          </div>
          <div class="settings-entry-grid">
            <article class="settings-entry-card">
              <span>{escape("Import")}</span>
              <strong>{escape("Source intake and attachment entry")}</strong>
              <p>{escape(settings.import_export_note)}</p>
            </article>
            <article class="settings-entry-card">
              <span>{escape("Export")}</span>
              <strong>{escape("Memory and content export entry")}</strong>
              <p>{escape(settings.import_export_note)}</p>
            </article>
          </div>
        </section>

        <section class="settings-section">
          <div class="section-head">
            <p class="kicker">{escape("Learning-memory management" if lang == "en" else "学习记忆管理")}</p>
            <span class="section-chip">{escape("Read-only snapshot")}</span>
          </div>
          <div class="settings-entry-grid">
            <article class="settings-entry-card">
              <span>{escape("Memory posture" if lang == "en" else "记忆姿态")}</span>
              <strong>{escape(f"Validation-gated long-term memory · short-term TTL {runtime_policy.memory.short_term_ttl_hours}h")}</strong>
              <p>{escape(settings.memory_note)}</p>
            </article>
            <article class="settings-entry-card">
              <span>{escape("Validation state" if lang == "en" else "验证状态")}</span>
              <strong>{escape("Promotion requires repeated validation")}</strong>
              <p>{escape(f"Promotion floor: {runtime_policy.memory.validation_count_for_promotion} validations")}</p>
            </article>
          </div>
          <div class="settings-mini-grid">
            {memory_rows}
          </div>
        </section>

        <section class="settings-section">
          <div class="section-head">
            <p class="kicker">{escape("Data lifecycle / retention" if lang == "en" else "数据生命周期 / 保留")}</p>
            <span class="section-chip">{escape("Summary matrix")}</span>
          </div>
          <div class="settings-retention-grid">
            {retention_rows}
          </div>
        </section>

        <section class="settings-section">
          <div class="section-head">
            <p class="kicker">{escape("Runtime policy / token budget" if lang == "en" else "Runtime 策略 / token budget")}</p>
            <span class="section-chip">{escape(settings.policy_note)}</span>
          </div>
          <div class="settings-policy-grid">
            <article class="settings-policy-card">
              <span>{escape("Review cadence" if lang == "en" else "复习频率")}</span>
              <div class="settings-mini-grid">
                {review_rows}
              </div>
            </article>
            <article class="settings-policy-card">
              <span>{escape("Checkpoint thresholds" if lang == "en" else "检查点阈值")}</span>
              <div class="settings-mini-grid">
                {checkpoint_rows}
              </div>
            </article>
            <article class="settings-policy-card">
              <span>{escape("Token budgets" if lang == "en" else "Token 预算")}</span>
              <div class="settings-mini-grid">
                {token_rows}
              </div>
            </article>
            <article class="settings-policy-card">
              <span>{escape("Memory policy" if lang == "en" else "记忆策略")}</span>
              <div class="settings-mini-grid">
                {memory_rows}
              </div>
            </article>
          </div>
        </section>
      </div>
    """


def _render_top_actions(lang: str) -> str:
    import_label, _ = _label_pair(lang, "导入", "Import")
    export_primary, _ = _label_pair(lang, "导出", "Export")
    return f"""
      <div class="top-actions" aria-label="Import and export entry points">
        <a class="ghost-action" href="#import" aria-disabled="true">{escape(import_label)}<span>{escape(' / Import' if lang == 'zh' else ' / 导入')}</span></a>
        <a class="ghost-action" href="#export" aria-disabled="true">{escape(export_primary)}<span>{escape(' / Export' if lang == 'zh' else ' / 导出')}</span></a>
      </div>
    """


def _render_view_panel(view: str, lang: str, snapshot: WorkspaceShellSnapshot) -> str:
    copy = _VIEW_COPY[view]
    title, title_secondary = _label_pair(lang, copy.zh_title, copy.en_title)
    kicker, _ = _label_pair(lang, copy.zh_kicker, copy.en_kicker)
    description, description_secondary = _label_pair(lang, copy.zh_description, copy.en_description)

    if view == "home":
        note = "只读壳层 / Read-only shell" if snapshot.read_only and lang == "zh" else "Read-only shell / 只读壳层"
        home = snapshot.home
        conversation = "".join(_render_chat_message(turn, lang) for turn in home.conversation)
        validation_text = "请输入内容后再发送。" if lang == "zh" else "Enter a message before sending."
        composer_label = "发送" if lang == "zh" else "Send"
        sending_label = "发送中..." if lang == "zh" else "Sending..."
        placeholder_text = "在这里输入消息..." if lang == "zh" else "Type your message here..."
        cards = f"""
          <div class="home-layout">
            <section class="conversation-surface" aria-label="{escape('Conversation' if lang == 'en' else '对话')}" data-surface="conversation">
              <div class="conversation-head">
                <div>
                  <p class="kicker">{escape('Primary surface' if lang == 'en' else '主视觉')}</p>
                  <h3>{escape('Conversation first' if lang == 'en' else '对话主视觉')}</h3>
                  <div class="conversation-meta">
                    <span class="meta-pill">{escape(home.current_target_en if lang == 'en' else home.current_target_zh)}</span>
                    <span class="meta-pill">{escape(home.current_stage_en if lang == 'en' else home.current_stage_zh)}</span>
                  </div>
                </div>
                <div class="home-hint">{escape('左侧切换页面，右侧只放轻量摘要。' if lang == 'zh' else 'Use the sidebar to switch pages; keep only compact summaries on the right.')}</div>
              </div>
              <div class="conversation-stream">
                {conversation}
              </div>
              <form class="composer" aria-label="{escape('Compose a follow-up question' if lang == 'en' else '继续对话输入')}" data-section="composer" data-validation-message="{escape(validation_text)}" data-sending-label="{escape(sending_label)}">
                <label class="composer-label" for="composer-text">{escape(home.composer_en if lang == 'en' else home.composer_zh)}</label>
                <div class="composer-row">
                  <textarea id="composer-text" name="text" rows="3" autocomplete="off" placeholder="{escape(placeholder_text)}" data-composer-input></textarea>
                  <button class="composer-submit" type="submit" data-submit-label="{escape(composer_label)}">{escape(composer_label)}</button>
                </div>
                <p class="composer-validation" data-composer-validation hidden></p>
              </form>
            </section>

            <aside class="summary-rail" aria-label="{escape('Learning state summaries' if lang == 'en' else '学习状态摘要')}">
              {_render_runtime_summary(snapshot.runtime_status, lang)}
              {_render_summary_card(home.baseline, lang)}
              {_render_summary_card(home.next_checkpoint, lang)}
              {_render_summary_card(home.learning_memory, lang)}
            </aside>
          </div>
        """
    elif view == "materials":
        note = "只读资料库 / Read-only materials library" if lang == "zh" else "Read-only materials library / 只读资料库"
        cards = _render_materials_view(snapshot.materials, lang)
    elif view == "path":
        note = "只读学习路径 / Read-only learning path" if lang == "zh" else "Read-only learning path / 只读学习路径"
        cards = _render_learning_path_view(snapshot.path, lang)
    elif view == "history":
        note = "只读历史视图 / Read-only history view" if lang == "zh" else "Read-only history view / 只读历史视图"
        cards = _render_history_view(snapshot.history, lang)
    elif view == "settings":
        note = "只读设置视图 / Read-only settings view" if lang == "zh" else "Read-only settings view / 只读设置视图"
        cards = _render_settings_view(snapshot.settings, lang)
    else:
        note = "页面壳层 / Page shell" if lang == "zh" else "Page shell / 页面壳层"
        scope_text = _label_pair(lang, "这一页仅保留视图壳层，详细内容留给后续 issue。", "This page only keeps the view shell; details are deferred to later issues.")[0]
        boundary_text = _label_pair(lang, "壳层只负责切换视图和语言。", "The shell only switches views and language.")[0]
        cards = """
          <div class="status-grid">
            <article class="status-card">
              <span>Scope</span>
              <strong>Placeholder view</strong>
              <p>{scope_text}</p>
            </article>
            <article class="status-card">
              <span>Boundary</span>
              <strong>Read only</strong>
              <p>{boundary_text}</p>
            </article>
          </div>
        """.format(scope_text=escape(scope_text), boundary_text=escape(boundary_text))

    return f"""
      <section class="view-panel" data-view="{escape(view)}" aria-live="polite">
        <div class="view-head">
          <div>
            <p class="kicker">{escape(kicker)}</p>
            <h2>{escape(title)}</h2>
            <div class="secondary-copy">{escape(title_secondary)}</div>
          </div>
          <span class="note-pill">{escape(note)}</span>
        </div>
        <p class="lead">{escape(description)}</p>
        <p class="lead secondary">{escape(description_secondary)}</p>
        {cards}
        <div class="inline-actions">
          <a class="inline-link" href="{escape(_build_url(view='home', lang=lang))}#import">{escape('导入入口' if lang == 'zh' else 'Import entry')}</a>
          <a class="inline-link" href="{escape(_build_url(view='home', lang=lang))}#export">{escape('导出入口' if lang == 'zh' else 'Export entry')}</a>
        </div>
      </section>
    """


def render_workspace_shell_html(
    *,
    view: str | None = None,
    lang: str | None = None,
    snapshot: WorkspaceShellSnapshot | None = None,
) -> str:
    shell_snapshot = snapshot or WorkspaceShellSnapshot()
    active_view = _pick_view(view or shell_snapshot.default_view)
    if active_view not in shell_snapshot.available_views:
        active_view = shell_snapshot.default_view
    active_lang = _pick_lang(lang or shell_snapshot.default_lang)
    if active_lang not in shell_snapshot.available_languages:
        active_lang = shell_snapshot.default_lang
    shell_title, shell_title_secondary = _label_pair(active_lang, "学习工作台", "Learning Workspace")
    shell_kicker, shell_kicker_secondary = _label_pair(active_lang, "只读应用壳", "Read-only app shell")
    page_marker, page_marker_secondary = _label_pair(active_lang, "当前页面", "Current view")

    nav = "".join(_render_nav_item(item_view, active_lang, active_view) for item_view in shell_snapshot.available_views)

    return f"""<!doctype html>
<html lang="{escape('zh-CN' if active_lang == 'zh' else 'en')}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{escape(shell_title)} / {escape(shell_title_secondary)}</title>
    <style>
      :root {{
        color-scheme: light;
        --bg: #f3efe6;
        --bg-alt: #e7dfd0;
        --panel: rgba(255, 255, 255, 0.82);
        --panel-strong: rgba(250, 246, 238, 0.98);
        --line: rgba(31, 41, 55, 0.12);
        --line-strong: rgba(31, 41, 55, 0.18);
        --text: #16202a;
        --muted: #5f6c79;
        --accent: #0f766e;
        --accent-soft: rgba(15, 118, 110, 0.12);
        --accent-2: #b45309;
        --shadow: 0 24px 60px rgba(20, 24, 28, 0.12);
        --radius-xl: 28px;
        --radius-lg: 22px;
        --radius-md: 16px;
        --sans: Inter, "Aptos", "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
      }}

      * {{
        box-sizing: border-box;
      }}

      body {{
        margin: 0;
        min-height: 100vh;
        font-family: var(--sans);
        color: var(--text);
        background:
          radial-gradient(circle at top left, rgba(15, 118, 110, 0.12), transparent 26%),
          radial-gradient(circle at top right, rgba(180, 83, 9, 0.10), transparent 28%),
          linear-gradient(180deg, var(--bg) 0%, var(--bg-alt) 100%);
      }}

      a {{
        color: inherit;
        text-decoration: none;
      }}

      .app-shell {{
        display: grid;
        grid-template-columns: 300px minmax(0, 1fr);
        min-height: 100vh;
      }}

      .sidebar {{
        position: fixed;
        top: 0;
        left: 0;
        width: 300px;
        align-self: start;
        min-height: 100vh;
        height: 100vh;
        overflow-y: auto;
        padding: 28px 20px 20px;
        background:
          linear-gradient(180deg, rgba(19, 32, 44, 0.98), rgba(16, 26, 36, 0.98)),
          radial-gradient(circle at top, rgba(15, 118, 110, 0.18), transparent 34%);
        color: #eef4f8;
        border-right: 1px solid rgba(255, 255, 255, 0.06);
      }}

      .brand {{
        display: grid;
        gap: 10px;
        padding: 4px 4px 18px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
      }}

      .brand h1 {{
        margin: 0;
        font-size: 28px;
        line-height: 1.05;
        letter-spacing: -0.04em;
      }}

      .brand .kicker {{
        margin: 0;
        color: rgba(238, 244, 248, 0.68);
        font-size: 13px;
      }}

      .brand .secondary-copy {{
        color: rgba(238, 244, 248, 0.58);
        font-size: 13px;
      }}

      .sidebar-nav {{
        display: grid;
        gap: 10px;
        padding: 18px 0;
      }}

      .nav-item {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 14px;
        padding: 14px 15px;
        border-radius: 18px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        background: rgba(255, 255, 255, 0.04);
        transition: transform 0.16s ease, border-color 0.16s ease, background 0.16s ease;
      }}

      .nav-item:hover {{
        transform: translateY(-1px);
        border-color: rgba(255, 255, 255, 0.14);
        background: rgba(255, 255, 255, 0.08);
      }}

      .nav-item.is-active {{
        background: rgba(15, 118, 110, 0.22);
        border-color: rgba(110, 231, 183, 0.36);
      }}

      .nav-copy {{
        display: grid;
        gap: 3px;
      }}

      .nav-copy strong {{
        font-size: 15px;
        font-weight: 650;
      }}

      .nav-copy small {{
        color: rgba(238, 244, 248, 0.62);
        font-size: 12px;
      }}

      .nav-mark {{
        color: rgba(110, 231, 183, 0.9);
        font-size: 24px;
        line-height: 1;
      }}

      .sidebar-footer {{
        display: grid;
        gap: 14px;
        padding-top: 8px;
      }}

      .language-toggle {{
        display: inline-flex;
        gap: 8px;
        padding: 6px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.06);
      }}

      .lang-pill {{
        padding: 9px 14px;
        border-radius: 999px;
        color: rgba(238, 244, 248, 0.76);
        border: 1px solid transparent;
      }}

      .lang-pill.active {{
        color: #0f1720;
        background: #f8fafc;
      }}

      .sidebar-note {{
        color: rgba(238, 244, 248, 0.68);
        line-height: 1.6;
        font-size: 13px;
      }}

      .content {{
        display: grid;
        grid-template-rows: auto 1fr;
        padding: 24px;
        gap: 20px;
        grid-column: 2;
      }}

      .topbar {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        padding: 20px 22px;
        border: 1px solid var(--line);
        border-radius: var(--radius-xl);
        background: var(--panel);
        box-shadow: var(--shadow);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
      }}

      .topbar h2 {{
        margin: 2px 0 0;
        font-size: 24px;
        letter-spacing: -0.03em;
      }}

      .topbar .kicker {{
        margin: 0;
        color: var(--muted);
        font-size: 13px;
      }}

      .topbar .secondary-copy {{
        color: var(--muted);
        font-size: 13px;
      }}

      .top-actions {{
        display: inline-flex;
        gap: 10px;
        flex-wrap: wrap;
        justify-content: flex-end;
      }}

      .ghost-action,
      .inline-link {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        border-radius: 999px;
        border: 1px solid var(--line-strong);
        background: rgba(255, 255, 255, 0.58);
        padding: 10px 14px;
        color: var(--text);
        transition: transform 0.16s ease, border-color 0.16s ease, background 0.16s ease;
      }}

      .ghost-action:hover,
      .inline-link:hover {{
        transform: translateY(-1px);
        border-color: rgba(15, 118, 110, 0.35);
        background: rgba(255, 255, 255, 0.72);
      }}

      .ghost-action span {{
        color: var(--muted);
        font-size: 12px;
      }}

      .panel {{
        border-radius: var(--radius-xl);
        padding: 28px;
        border: 1px solid var(--line);
        background: var(--panel-strong);
        box-shadow: var(--shadow);
        min-height: 0;
      }}

      .view-panel {{
        display: grid;
        gap: 18px;
      }}

      .view-head {{
        display: flex;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
        align-items: start;
      }}

      .view-head h2 {{
        margin: 0;
        font-size: clamp(28px, 4vw, 44px);
        line-height: 1.04;
        letter-spacing: -0.04em;
      }}

      .kicker {{
        margin: 0 0 10px;
        color: var(--accent);
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
      }}

      .secondary-copy,
      .lead.secondary {{
        color: var(--muted);
      }}

      .lead {{
        margin: 0;
        max-width: 72ch;
        line-height: 1.7;
      }}

      .note-pill {{
        display: inline-flex;
        align-items: center;
        padding: 8px 12px;
        border-radius: 999px;
        border: 1px solid rgba(15, 118, 110, 0.18);
        background: var(--accent-soft);
        color: var(--accent);
        font-size: 12px;
        font-weight: 650;
      }}

      .status-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 14px;
      }}

      .materials-layout {{
        display: grid;
        gap: 18px;
      }}

      .materials-hero {{
        display: grid;
        gap: 16px;
        padding: 22px;
        border-radius: 24px;
        border: 1px solid rgba(15, 118, 110, 0.16);
        background:
          linear-gradient(180deg, rgba(15, 118, 110, 0.08), rgba(255, 255, 255, 0.72)),
          radial-gradient(circle at top right, rgba(180, 83, 9, 0.08), transparent 28%);
      }}

      .materials-hero h3 {{
        margin: 0;
        font-size: clamp(26px, 3vw, 38px);
        letter-spacing: -0.04em;
      }}

      .hero-copy {{
        margin: 10px 0 0;
        max-width: 80ch;
        color: var(--muted);
        line-height: 1.6;
      }}

      .hero-stats {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
      }}

      .hero-stat {{
        display: grid;
        gap: 10px;
        padding: 16px;
        border-radius: 18px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.7);
      }}

      .hero-stat span {{
        color: var(--muted);
        font-size: 12px;
        font-weight: 650;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }}

      .hero-stat strong {{
        font-size: 16px;
        line-height: 1.4;
      }}

      .hero-stat p {{
        margin: 0;
        color: var(--muted);
        line-height: 1.5;
      }}

      .type-chip-list,
      .chip-row,
      .material-mini-list,
      .provenance-strip,
      .card-badges {{
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
      }}

      .type-chip,
      .scope-chip,
      .mini-chip,
      .metric-pill,
      .section-chip,
      .card-badge,
      .empty-chip {{
        display: inline-flex;
        align-items: center;
        padding: 7px 10px;
        border-radius: 999px;
        background: rgba(15, 118, 110, 0.10);
        border: 1px solid rgba(15, 118, 110, 0.16);
        color: #134e4a;
        font-size: 12px;
        line-height: 1;
      }}

      .empty-chip {{
        background: rgba(31, 41, 55, 0.05);
        border-color: rgba(31, 41, 55, 0.10);
        color: var(--muted);
      }}

      .section-chip,
      .card-badge {{
        background: rgba(31, 41, 55, 0.05);
        border-color: rgba(31, 41, 55, 0.10);
        color: var(--muted);
      }}

      .materials-section {{
        display: grid;
        gap: 14px;
      }}

      .path-layout {{
        display: grid;
        gap: 18px;
      }}

      .path-hero {{
        display: grid;
        gap: 16px;
        padding: 22px;
        border-radius: 24px;
        border: 1px solid rgba(15, 118, 110, 0.16);
        background:
          linear-gradient(180deg, rgba(15, 118, 110, 0.08), rgba(255, 255, 255, 0.74)),
          radial-gradient(circle at top right, rgba(180, 83, 9, 0.08), transparent 28%);
      }}

      .path-hero h3 {{
        margin: 0;
        font-size: clamp(26px, 3vw, 38px);
        letter-spacing: -0.04em;
      }}

      .path-summary {{
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
      }}

      .path-summary-card {{
        display: grid;
        gap: 10px;
        padding: 16px;
        border-radius: 18px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.74);
      }}

      .path-summary-card span {{
        color: var(--muted);
        font-size: 12px;
        font-weight: 650;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }}

      .path-summary-card strong {{
        font-size: 16px;
        line-height: 1.4;
      }}

      .path-summary-card p {{
        margin: 0;
        color: var(--muted);
        line-height: 1.5;
      }}

      .path-section {{
        display: grid;
        gap: 14px;
      }}

      .path-board {{
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 14px;
      }}

      .path-node {{
        display: grid;
        gap: 14px;
        padding: 18px;
        border-radius: 22px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.76);
      }}

      .path-node.is-current {{
        border-color: rgba(15, 118, 110, 0.36);
        background:
          linear-gradient(180deg, rgba(15, 118, 110, 0.10), rgba(255, 255, 255, 0.86)),
          rgba(255, 255, 255, 0.88);
        box-shadow: 0 18px 36px rgba(15, 118, 110, 0.12);
        transform: translateY(-1px);
      }}

      .path-node-head {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        align-items: start;
      }}

      .path-node h3 {{
        margin: 0;
        font-size: 20px;
        letter-spacing: -0.03em;
      }}

      .path-node-badge {{
        display: inline-flex;
        align-items: center;
        padding: 7px 10px;
        border-radius: 999px;
        border: 1px solid rgba(15, 118, 110, 0.18);
        background: rgba(15, 118, 110, 0.10);
        color: #134e4a;
        font-size: 12px;
        font-weight: 650;
        white-space: nowrap;
      }}

      .path-node-objective {{
        margin: 0;
        color: var(--muted);
        line-height: 1.6;
      }}

      .path-node-grid {{
        display: grid;
        gap: 10px;
      }}

      .path-node-field {{
        display: grid;
        gap: 5px;
        padding: 12px;
        border-radius: 16px;
        background: rgba(31, 41, 55, 0.04);
      }}

      .path-node-field span {{
        color: var(--muted);
        font-size: 12px;
        font-weight: 650;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }}

      .path-node-field strong {{
        font-size: 14px;
        line-height: 1.45;
        word-break: break-word;
      }}

      .path-node-field small {{
        color: var(--muted);
        line-height: 1.45;
      }}

      .path-node-foot {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        align-items: end;
      }}

      .path-node-order {{
        display: grid;
        gap: 5px;
      }}

      .path-node-order span {{
        color: var(--muted);
        font-size: 12px;
        font-weight: 650;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }}

      .path-node-order strong {{
        font-size: 14px;
      }}

      .path-node-order small,
      .path-node-note {{
        color: var(--muted);
        line-height: 1.5;
      }}

      .path-node-action {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 10px 14px;
        border-radius: 999px;
        border: 1px solid rgba(15, 118, 110, 0.20);
        background: rgba(15, 118, 110, 0.10);
        color: #0f766e;
        font-weight: 650;
        white-space: nowrap;
      }}

      .path-version-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
      }}

      .path-version-card {{
        display: grid;
        gap: 8px;
        padding: 16px;
        border-radius: 18px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.72);
      }}

      .path-version-head {{
        display: flex;
        justify-content: space-between;
        gap: 10px;
        align-items: start;
      }}

      .path-version-card p {{
        margin: 0;
        color: var(--muted);
        line-height: 1.5;
      }}

      .path-version-badge {{
        display: inline-flex;
        align-items: center;
        padding: 7px 10px;
        border-radius: 999px;
        background: rgba(31, 41, 55, 0.05);
        border: 1px solid rgba(31, 41, 55, 0.10);
        color: var(--muted);
        font-size: 12px;
        line-height: 1;
        white-space: nowrap;
      }}

      .history-layout,
      .settings-layout {{
        display: grid;
        gap: 18px;
      }}

      .history-hero,
      .settings-hero {{
        display: grid;
        gap: 16px;
        padding: 22px;
        border-radius: 24px;
        border: 1px solid rgba(15, 118, 110, 0.16);
        background:
          linear-gradient(180deg, rgba(15, 118, 110, 0.08), rgba(255, 255, 255, 0.74)),
          radial-gradient(circle at top right, rgba(180, 83, 9, 0.08), transparent 28%);
      }}

      .summary-strip,
      .history-grid,
      .settings-entry-grid,
      .settings-mini-grid,
      .settings-retention-grid,
      .settings-policy-grid,
      .details-grid {{
        display: grid;
        gap: 12px;
      }}

      .summary-strip {{
        grid-template-columns: repeat(3, minmax(0, 1fr));
      }}

      .history-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}

      .settings-entry-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}

      .settings-mini-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}

      .settings-retention-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}

      .settings-policy-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}

      .summary-card,
      .history-card,
      .settings-entry-card,
      .settings-policy-card,
      .settings-row,
      .details-card {{
        display: grid;
        gap: 10px;
        padding: 18px;
        border-radius: 22px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.74);
      }}

      .history-card-head,
      .settings-row-head {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        align-items: start;
      }}

      .history-card-grid,
      .settings-row-grid {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px;
      }}

      .history-card-field,
      .settings-row-field,
      .settings-mini-row {{
        display: grid;
        gap: 6px;
        padding: 12px;
        border-radius: 16px;
        background: rgba(31, 41, 55, 0.04);
      }}

      .history-card-field-wide,
      .settings-card-wide {{
        grid-column: 1 / -1;
      }}

      .history-card-field span,
      .settings-row-field span,
      .settings-mini-row span,
      .summary-card span,
      .settings-entry-card span,
      .settings-policy-card span,
      .details-card span {{
        color: var(--muted);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }}

      .history-card-field strong,
      .settings-row-field strong,
      .settings-mini-row strong,
      .summary-card strong,
      .settings-entry-card strong,
      .settings-policy-card strong,
      .details-card strong {{
        line-height: 1.45;
        word-break: break-word;
      }}

      .history-card-foot {{
        margin: 0;
        color: var(--muted);
        font-size: 12px;
        line-height: 1.4;
      }}

      .audit-details {{
        border-radius: 22px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.72);
        padding: 16px 18px;
      }}

      .audit-details summary {{
        cursor: pointer;
        font-weight: 650;
        list-style: none;
      }}

      .audit-details summary::-webkit-details-marker {{
        display: none;
      }}

      .details-body {{
        margin-top: 14px;
      }}

      .details-list {{
        margin: 0;
        padding-left: 18px;
        color: var(--muted);
        line-height: 1.6;
      }}

      .section-head {{
        display: flex;
        justify-content: space-between;
        gap: 10px;
        align-items: center;
        flex-wrap: wrap;
      }}

      .material-card,
      .contribution-card {{
        display: grid;
        gap: 14px;
        padding: 18px;
        border-radius: 22px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.74);
      }}

      .materials-grid {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 14px;
      }}

      .contribution-grid {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 14px;
      }}

      .material-card-head,
      .contribution-head {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        align-items: start;
      }}

      .material-card h3 {{
        margin: 0;
        font-size: 22px;
        letter-spacing: -0.03em;
      }}

      .card-kicker {{
        margin: 0 0 6px;
        color: var(--muted);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }}

      .card-badges {{
        justify-content: flex-end;
      }}

      .material-fields {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }}

      .material-field {{
        display: grid;
        gap: 6px;
      }}

      .material-field-wide {{
        grid-column: 1 / -1;
      }}

      .material-field span,
      .section-label,
      .contribution-lines.muted {{
        color: var(--muted);
        font-size: 12px;
        letter-spacing: 0.04em;
      }}

      .material-field strong {{
        font-size: 14px;
        line-height: 1.55;
        word-break: break-word;
      }}

      .material-section {{
        display: grid;
        gap: 10px;
      }}

      .section-label {{
        text-transform: uppercase;
      }}

      .pipeline {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 10px;
      }}

      .pipeline-step {{
        display: grid;
        gap: 6px;
        padding: 12px;
        border-radius: 16px;
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.76);
      }}

      .pipeline-step.complete {{
        border-color: rgba(15, 118, 110, 0.22);
      }}

      .pipeline-step.active {{
        border-color: rgba(180, 83, 9, 0.22);
      }}

      .pipeline-step.guarded {{
        border-style: dashed;
      }}

      .pipeline-step span {{
        color: var(--muted);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }}

      .pipeline-step strong {{
        line-height: 1.5;
      }}

      .section-note {{
        margin: 0;
        color: var(--muted);
        line-height: 1.55;
      }}

      .contribution-head strong {{
        font-size: 18px;
      }}

      .contribution-lines {{
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
        line-height: 1.5;
      }}

      .home-layout {{
        display: grid;
        grid-template-columns: minmax(0, 1.8fr) minmax(320px, 1fr);
        gap: 16px;
        align-items: start;
      }}

      .conversation-surface {{
        display: grid;
        gap: 18px;
        padding: 26px;
        border-radius: 24px;
        border: 1px solid rgba(16, 185, 129, 0.16);
        background:
          linear-gradient(180deg, rgba(8, 15, 27, 0.96), rgba(13, 22, 35, 0.94)),
          radial-gradient(circle at top right, rgba(14, 165, 233, 0.10), transparent 34%),
          radial-gradient(circle at bottom left, rgba(16, 185, 129, 0.08), transparent 28%);
        color: #eff6fb;
        box-shadow: var(--shadow);
      }}

      .conversation-head {{
        display: flex;
        justify-content: space-between;
        gap: 18px;
        align-items: flex-start;
      }}

      .conversation-head h3 {{
        margin: 0;
        font-size: clamp(28px, 3vw, 40px);
        line-height: 1.05;
        letter-spacing: -0.04em;
      }}

      .conversation-meta {{
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 12px;
      }}

      .meta-pill {{
        display: inline-flex;
        align-items: center;
        padding: 7px 10px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.08);
        color: rgba(239, 246, 251, 0.84);
        font-size: 12px;
      }}

      .home-hint {{
        max-width: 32ch;
        color: rgba(239, 246, 251, 0.7);
        line-height: 1.6;
        font-size: 13px;
      }}

      .conversation-stream {{
        display: grid;
        gap: 12px;
      }}

      .chat-bubble {{
        max-width: min(760px, 90%);
        padding: 16px 18px;
        border-radius: 20px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
      }}

      .chat-bubble.system {{
        margin-right: auto;
      }}

      .chat-bubble.user {{
        margin-left: auto;
        background: rgba(15, 118, 110, 0.16);
      }}

      .chat-bubble.assistant {{
        background: rgba(255, 255, 255, 0.08);
      }}

      .chat-speaker {{
        margin-bottom: 8px;
        color: rgba(239, 246, 251, 0.68);
        font-size: 12px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }}

      .chat-body {{
        line-height: 1.68;
      }}

      .composer {{
        display: grid;
        gap: 12px;
        padding: 16px 18px;
        border-radius: 8px;
        border: 1px solid rgba(45, 212, 191, 0.38);
        background: rgba(15, 23, 42, 0.92);
        box-shadow: 0 14px 34px rgba(0, 0, 0, 0.22);
        position: sticky;
        bottom: 14px;
      }}

      .composer-label {{
        color: rgba(239, 246, 251, 0.72);
        line-height: 1.6;
        font-size: 14px;
      }}

      .composer-row {{
        display: grid;
        grid-template-columns: minmax(0, 1fr) auto;
        gap: 8px;
        align-items: stretch;
      }}

      .composer textarea {{
        width: 100%;
        min-height: 86px;
        resize: vertical;
        border: 1px solid rgba(226, 232, 240, 0.38);
        border-radius: 8px;
        padding: 11px 12px;
        background: rgba(255, 255, 255, 0.12);
        color: #eff6fb;
        font: inherit;
        line-height: 1.45;
      }}

      .composer textarea::placeholder {{
        color: rgba(226, 232, 240, 0.68);
      }}

      .composer textarea:focus {{
        outline: 2px solid rgba(20, 184, 166, 0.45);
        outline-offset: 2px;
      }}

      .composer textarea.is-invalid {{
        border-color: rgba(248, 113, 113, 0.86);
      }}

      .composer-submit {{
        min-width: 88px;
        min-height: 86px;
        border: 0;
        border-radius: 8px;
        padding: 0 16px;
        background: #14b8a6;
        color: #09201d;
        font: inherit;
        font-weight: 800;
        cursor: pointer;
      }}

      .composer-submit:disabled {{
        cursor: wait;
        opacity: 0.62;
      }}

      .composer-validation {{
        margin: 0;
        color: #fecaca;
        font-size: 13px;
      }}

      .runtime-summary code {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        color: var(--accent);
      }}

      .chat-bubble.is-pending {{
        opacity: 0.72;
      }}

      .summary-rail {{
        display: grid;
        gap: 12px;
      }}

      .status-card {{
        display: grid;
        gap: 10px;
        padding: 16px 16px 18px;
        border-radius: var(--radius-md);
        border: 1px solid var(--line);
        background: rgba(255, 255, 255, 0.62);
      }}

      .status-card span {{
        color: var(--muted);
        font-size: 12px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }}

      .status-card strong {{
        font-size: 17px;
      }}

      .status-card p {{
        margin: 0;
        color: var(--muted);
        line-height: 1.55;
      }}

      .inline-actions {{
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
      }}

      @media (max-width: 1080px) {{
        .app-shell {{
          grid-template-columns: 1fr;
        }}

        .sidebar {{
          position: relative;
          width: auto;
          height: auto;
          min-height: auto;
          border-right: 0;
          border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        }}

        .content {{
          grid-column: 1;
        }}

        .status-grid {{
          grid-template-columns: 1fr;
        }}

        .hero-stats,
        .materials-grid,
        .contribution-grid,
        .summary-strip,
        .history-grid,
        .settings-entry-grid,
        .settings-mini-grid,
        .settings-retention-grid,
        .settings-policy-grid,
        .material-fields,
        .path-summary,
        .path-board,
        .path-version-grid,
        .pipeline {{
          grid-template-columns: 1fr;
        }}

        .home-layout {{
          grid-template-columns: 1fr;
        }}

        .path-node-foot,
        .path-node-head {{
          align-items: start;
          flex-direction: column;
        }}

        .chat-bubble {{
          max-width: 100%;
        }}
      }}

      @media (max-width: 760px) {{
        .content {{
          padding: 14px;
        }}

        .panel,
        .topbar {{
          padding: 18px;
          border-radius: 22px;
        }}

        .topbar,
        .view-head {{
          align-items: start;
        }}

        .top-actions {{
          justify-content: flex-start;
        }}

        .material-card-head,
        .contribution-head,
        .section-head {{
          align-items: start;
        }}

        .history-card-grid,
        .settings-row-grid {{
          grid-template-columns: 1fr;
        }}

        .composer-row {{
          grid-template-columns: 1fr;
        }}

        .composer-submit {{
          min-height: 44px;
        }}
      }}
    </style>
  </head>
  <body data-lang="{escape(active_lang)}" data-view="{escape(active_view)}" data-conversation-id="{escape(shell_snapshot.runtime_status.conversation_id or '')}">
    <div class="app-shell">
      <aside class="sidebar">
        <section class="brand">
          <p class="kicker">{escape(shell_kicker)}</p>
          <h1>{escape(shell_title)}</h1>
          <div class="secondary-copy">{escape(shell_title_secondary)}</div>
        </section>

        <nav class="sidebar-nav" aria-label="Primary navigation">
          {nav}
        </nav>

        <footer class="sidebar-footer">
          {_render_language_toggle(active_lang, active_view)}
          <div class="sidebar-note">
            {escape('只读壳层，只负责切换视图与语言。' if active_lang == 'zh' else 'Read-only shell that only switches views and language.')}
          </div>
        </footer>
      </aside>

      <div class="content">
        <header class="topbar">
          <div>
            <p class="kicker">{escape(shell_kicker)}</p>
            <h2>{escape(shell_title)}</h2>
            <div class="secondary-copy">{escape(shell_title_secondary)}</div>
            <div class="secondary-copy">{escape(page_marker)} / {escape(page_marker_secondary)}</div>
          </div>
          {_render_top_actions(active_lang)}
        </header>

        <main class="panel">
          {_render_view_panel(active_view, active_lang, shell_snapshot)}
        </main>
      </div>
    </div>
    <script>
      (() => {{
        const body = document.body;
        const form = document.querySelector('[data-section="composer"]');
        const stream = document.querySelector('.conversation-stream');
        const input = document.querySelector('[data-composer-input]');
        const validation = document.querySelector('[data-composer-validation]');
        const submit = document.querySelector('.composer-submit');
        const lang = body.dataset.lang || 'zh';
        const view = body.dataset.view || 'home';

        const labels = {{
          user: lang === 'en' ? 'You' : '你',
          assistant: lang === 'en' ? 'Learning agent' : '学习助手',
          system: lang === 'en' ? 'System' : '系统',
          network: lang === 'en' ? 'The message could not be sent.' : '消息发送失败。',
        }};

        const escapeHtml = (value) => String(value)
          .replaceAll('&', '&amp;')
          .replaceAll('<', '&lt;')
          .replaceAll('>', '&gt;')
          .replaceAll('"', '&quot;')
          .replaceAll("'", '&#39;');

        const messageText = (message) => message.text || (lang === 'en' ? message.en_text : message.zh_text) || message.en_text || message.zh_text || '';

        const messageHtml = (message, pending = false) => {{
          const role = message.role || 'assistant';
          const speaker = labels[role] || role;
          return `<article class="chat-bubble ${{escapeHtml(role)}}${{pending ? ' is-pending' : ''}}">
            <div class="chat-speaker">${{escapeHtml(speaker)}}</div>
            <div class="chat-body">${{escapeHtml(messageText(message))}}</div>
          </article>`;
        }};

        const renderMessages = (messages) => {{
          if (!stream || !Array.isArray(messages)) return;
          stream.innerHTML = messages.map((message) => messageHtml(message)).join('');
          stream.scrollTop = stream.scrollHeight;
        }};

        const updateRuntimeSummary = (payload) => {{
          const status = payload.provider_status || payload.workspace_projection?.snapshot?.runtime_status || {{}};
          const runtime = payload.workspace_projection?.snapshot?.runtime_status || {{}};
          const conversationId = payload.conversation_id || runtime.conversation_id || body.dataset.conversationId || 'local-conversation';
          body.dataset.conversationId = conversationId;
          const setText = (selector, value) => {{
            const element = document.querySelector(selector);
            if (element && value !== undefined && value !== null) element.textContent = value;
          }};
          setText('[data-conversation-id-value]', conversationId);
          setText('[data-runtime-state]', payload.runtime_status || runtime.runtime_status || 'active');
          setText('[data-provider-mode]', status.mode || runtime.provider_mode || 'no-key');
          setText('[data-provider-status]', status.status || runtime.provider_status || 'completed');
          setText('[data-provider-summary]', status.summary || runtime.provider_summary || '');
        }};

        const setValidation = (message) => {{
          if (!validation || !input) return;
          validation.textContent = message || '';
          validation.hidden = !message;
          input.classList.toggle('is-invalid', Boolean(message));
          input.setAttribute('aria-invalid', message ? 'true' : 'false');
        }};

        const setSubmitting = (isSubmitting) => {{
          if (!submit || !input) return;
          submit.disabled = isSubmitting;
          input.disabled = isSubmitting;
          submit.textContent = isSubmitting ? form.dataset.sendingLabel : submit.dataset.submitLabel;
        }};

        const clientMessageId = () => {{
          if (window.crypto?.randomUUID) return `ui-${{window.crypto.randomUUID()}}`;
          return `ui-${{Date.now().toString(36)}}-${{Math.random().toString(36).slice(2)}}`;
        }};

        const loadWorkspace = async () => {{
          try {{
            const params = new URLSearchParams({{ lang, view }});
            if (body.dataset.conversationId) params.set('conversation_id', body.dataset.conversationId);
            const response = await fetch(`/workspace?${{params.toString()}}`);
            if (!response.ok) return;
            const payload = await response.json();
            if (payload.messages?.length) renderMessages(payload.messages);
            updateRuntimeSummary(payload);
          }} catch (_error) {{
            return;
          }}
        }};

        form?.addEventListener('submit', async (event) => {{
          event.preventDefault();
          const text = input?.value || '';
          if (!text.trim()) {{
            setValidation(form.dataset.validationMessage);
            return;
          }}
          setValidation('');
          const payload = {{
            conversation_id: body.dataset.conversationId || null,
            client_message_id: clientMessageId(),
            text,
            lang,
            view,
          }};
          setSubmitting(true);
          if (stream) {{
            stream.insertAdjacentHTML('beforeend', messageHtml({{ role: 'user', text }}, true));
            stream.scrollTop = stream.scrollHeight;
          }}
          try {{
            const response = await fetch('/message', {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json' }},
              body: JSON.stringify(payload),
            }});
            const result = await response.json();
            if (!response.ok) {{
              setValidation(result.message || labels.network);
              return;
            }}
            renderMessages(result.workspace_projection?.snapshot?.home?.conversation || [result.user_message, result.assistant_message]);
            updateRuntimeSummary(result);
            input.value = '';
          }} catch (_error) {{
            setValidation(labels.network);
          }} finally {{
            setSubmitting(false);
          }}
        }});

        loadWorkspace();
      }})();
    </script>
  </body>
</html>
"""


def build_workspace_shell_app(snapshot_provider: Callable[[], WorkspaceShellSnapshot] | None = None):
    message_api = None

    def application(environ, start_response):
        nonlocal message_api
        path = environ.get("PATH_INFO", "/")
        if path in ("/message", "/workspace"):
            if message_api is None:
                from .message_api import create_default_message_api

                message_api = create_default_message_api()
            return message_api.wsgi_app(environ, start_response)

        if path not in ("", "/"):
            start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
            return [b"Not Found"]

        query = parse_qs(environ.get("QUERY_STRING", ""))
        snapshot = snapshot_provider() if snapshot_provider is not None else WorkspaceShellSnapshot()
        conversation_id = query.get("conversation_id", [None])[0]
        if conversation_id:
            snapshot = replace(
                snapshot,
                runtime_status=replace(snapshot.runtime_status, conversation_id=conversation_id),
            )
        html = render_workspace_shell_html(
            view=query.get("view", ["home"])[0],
            lang=query.get("lang", ["zh"])[0],
            snapshot=snapshot,
        )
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


def serve_workspace_shell(*, host: str = "127.0.0.1", port: int = 4173) -> None:
    application = build_workspace_shell_app()
    with make_server(host, port, application) as server:
        print(f"Learning Workspace shell listening on http://{host}:{port}")
        server.serve_forever()


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the learning workspace shell.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=4173, type=int)
    args = parser.parse_args(list(argv) if argv is not None else None)
    serve_workspace_shell(host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

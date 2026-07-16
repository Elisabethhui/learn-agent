from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from html import escape
from typing import Mapping, Sequence

from wsgiref.simple_server import make_server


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
class BaselineState:
    baseline_id: str
    status: str
    placement_stage: str
    rubric_summary: tuple[str, ...]
    diagnostic_notes: tuple[str, ...]
    updated_at: datetime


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
    updated_at: datetime


@dataclass(frozen=True)
class MemoryState:
    short_term_summary: tuple[str, ...]
    long_term_summary: tuple[str, ...]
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


@dataclass(frozen=True)
class RuntimeEvent:
    event_id: str
    occurred_at: datetime
    event_type: str
    severity: str
    actor: str
    title: str
    summary: str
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
    current_target: CurrentTargetState
    baseline: BaselineState
    curriculum: CurriculumState
    memory: MemoryState
    provenance: ProvenanceState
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
    adapter_boundary = AdapterBoundary(
        name="learning-agent runtime shell",
        read_methods=("load_runtime_state()",),
        write_methods=("append_event(event)",),
        guarantees=(
            "state is read-only to the UI",
            "mock and real providers must share the same schema",
            "business logic stays outside the shell boundary",
        ),
    )

    events = RuntimeEventLog(
        entries=(
            RuntimeEvent(
                event_id="evt-0001",
                occurred_at=timestamp,
                event_type="target.loaded",
                severity="info",
                actor="system",
                title="Current target loaded",
                summary="The shell is showing the current learning target without attempting clarification logic.",
                provenance_refs=("target:target-001",),
                state_refs=("target-001",),
                payload={"surface": "current target"},
            ),
            RuntimeEvent(
                event_id="evt-0002",
                occurred_at=timestamp,
                event_type="baseline.attached",
                severity="info",
                actor="system",
                title="Baseline snapshot attached",
                summary="The baseline stays diagnostic and separate from curriculum planning.",
                provenance_refs=("baseline:baseline-001",),
                state_refs=("baseline-001",),
                payload={"surface": "baseline"},
            ),
            RuntimeEvent(
                event_id="evt-0003",
                occurred_at=timestamp,
                event_type="curriculum.shell.initialized",
                severity="info",
                actor="system",
                title="Curriculum shell initialized",
                summary="The curriculum is visible as a lifecycle shell with no planning logic inside the UI.",
                provenance_refs=("curriculum:curriculum-001",),
                state_refs=("curriculum-001",),
                payload={"surface": "curriculum state"},
            ),
            RuntimeEvent(
                event_id="evt-0004",
                occurred_at=timestamp,
                event_type="memory.snapshot.loaded",
                severity="info",
                actor="system",
                title="Memory snapshot loaded",
                summary="Short-term and long-term memory remain separated and visible.",
                provenance_refs=("memory:memory-001",),
                state_refs=("memory-001",),
                payload={"surface": "memory state"},
            ),
            RuntimeEvent(
                event_id="evt-0005",
                occurred_at=timestamp,
                event_type="provenance.linked",
                severity="info",
                actor="system",
                title="Provenance state linked",
                summary="Source and contribution lineage are visible without making source decisions here.",
                provenance_refs=("source:src-001", "contribution:contrib-001"),
                state_refs=("provenance-001",),
                payload={"surface": "source / provenance state"},
            ),
        )
    )

    return LearningRuntimeState(
        current_target=CurrentTargetState(
            target_id="target-001",
            label="Build the learning-agent backend shell and UI shell",
            status="stable",
            confidence=0.68,
            source="user-defined issue scope",
            updated_at=timestamp,
            provenance_refs=("issue:backend-ui-shell", "prd:learning-agent"),
        ),
        baseline=BaselineState(
            baseline_id="baseline-001",
            status="diagnostic",
            placement_stage="foundation",
            rubric_summary=(
                "baseline stays diagnostic rather than collapsing into a single score",
                "curriculum placement is visible but not computed here",
            ),
            diagnostic_notes=(
                "prerequisite mastery placeholder",
                "misconception risk placeholder",
                "application readiness placeholder",
                "fluency placeholder",
                "self-regulation placeholder",
            ),
            updated_at=timestamp,
        ),
        curriculum=CurriculumState(
            curriculum_id="curriculum-001",
            lifecycle_state="draft",
            version="v0-shell",
            entry_stage="Foundation",
            current_stage="Foundation",
            next_action="await curriculum orchestrator",
            checkpoint_state="not scheduled",
            review_state="not scheduled",
            updated_at=timestamp,
        ),
        memory=MemoryState(
            short_term_summary=(
                "session-local shell notes",
                "no durable memory promotion in this issue",
            ),
            long_term_summary=(
                "no validated long-term memory yet",
            ),
            validation_state="unvalidated",
            visibility_state="mixed: short-term visible, long-term empty",
            retention_note="long-term memory remains gated by later governance logic",
            updated_at=timestamp,
        ),
        provenance=ProvenanceState(
            source_material_count=2,
            contribution_count=3,
            attached_count=2,
            detached_count=1,
            recompute_pending_count=0,
            latest_operation="shell-linked provenance view",
            updated_at=timestamp,
        ),
        event_log=events,
        adapter_boundary=adapter_boundary,
    )


def render_dashboard_html(state: LearningRuntimeState) -> str:
    target_chip = f"{escape(state.current_target.status)} target"
    curriculum_chip = f"{escape(state.curriculum.lifecycle_state)} curriculum"
    memory_chip = escape(state.memory.validation_state)
    provenance_chip = f"{state.provenance.attached_count} attached / {state.provenance.detached_count} detached"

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

      .card[data-section="event-timeline"] {{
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

      .kv span {{
        color: var(--muted);
      }}

      .stack {{
        display: grid;
        gap: 12px;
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
            baseline, curriculum, memory, provenance, and runtime events without introducing target
            clarification, baseline computation, or curriculum logic in this issue.
          </p>
          <div class="chips" aria-label="runtime summary chips">
            <span class="chip"><strong>Target</strong> {escape(target_chip)}</span>
            <span class="chip"><strong>Curriculum</strong> {escape(curriculum_chip)}</span>
            <span class="chip"><strong>Memory</strong> {escape(memory_chip)}</span>
            <span class="chip"><strong>Provenance</strong> {escape(provenance_chip)}</span>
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
        </aside>
      </header>

      <main class="grid">
        <section class="card" data-section="current-target">
          <h2>Current target</h2>
          <div class="kv-list">
            <div class="kv"><span>Target ID</span><code>{escape(state.current_target.target_id)}</code></div>
            <div class="kv"><span>Label</span><code>{escape(state.current_target.label)}</code></div>
            <div class="kv"><span>Status</span><code>{escape(state.current_target.status)}</code></div>
            <div class="kv"><span>Confidence</span><code>{state.current_target.confidence:.2f}</code></div>
            <div class="kv"><span>Source</span><code>{escape(state.current_target.source)}</code></div>
            <div class="kv"><span>Provenance</span><code>{escape(", ".join(state.current_target.provenance_refs))}</code></div>
          </div>
        </section>

        <section class="card" data-section="baseline">
          <h2>Baseline</h2>
          <div class="kv-list">
            <div class="kv"><span>Baseline ID</span><code>{escape(state.baseline.baseline_id)}</code></div>
            <div class="kv"><span>Status</span><code>{escape(state.baseline.status)}</code></div>
            <div class="kv"><span>Placement</span><code>{escape(state.baseline.placement_stage)}</code></div>
            <div class="kv"><span>Rubric</span><code>{escape(" | ".join(state.baseline.rubric_summary))}</code></div>
            <div class="kv"><span>Diagnostics</span><code>{escape(" | ".join(state.baseline.diagnostic_notes))}</code></div>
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
            <div class="kv"><span>Validation</span><code>{escape(state.memory.validation_state)}</code></div>
            <div class="kv"><span>Visibility</span><code>{escape(state.memory.visibility_state)}</code></div>
            <div class="kv"><span>Retention</span><code>{escape(state.memory.retention_note)}</code></div>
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
              <li>No target clarification logic.</li>
              <li>No baseline computation logic.</li>
              <li>No curriculum business logic.</li>
              <li>Mock and real providers must share this schema.</li>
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


def serve_dashboard(adapter: LearningAgentAdapter, *, host: str = "127.0.0.1", port: int = 4173) -> None:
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


def _format_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

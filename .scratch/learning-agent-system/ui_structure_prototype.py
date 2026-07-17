"""Three variants of the learning-agent IA, switchable via ?variant=, on a throwaway prototype route.

Run:
    python .scratch/learning-agent-system/ui_structure_prototype.py

This prototype is intentionally disposable. It only answers the UI structure question.
"""

from __future__ import annotations

import sys
from html import escape
from pathlib import Path
from typing import Iterable
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
import argparse

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from learning_agent.runtime_shell import build_mock_runtime_state  # noqa: E402

VARIANTS = ("A", "B", "C")
VIEWS = ("home", "materials", "path", "history", "settings")

VIEW_META = {
    "home": ("学习工作台", "Workspace"),
    "materials": ("资料库", "Library"),
    "path": ("学习路径", "Path"),
    "history": ("历史", "History"),
    "settings": ("设置", "Settings"),
}


def qv(query: dict[str, list[str]], key: str, default: str) -> str:
    value = query.get(key, [default])[0]
    return value if value else default


def build_link(
    current_query: dict[str, list[str]],
    *,
    view: str | None = None,
    variant: str | None = None,
    lang: str | None = None,
) -> str:
    params = {
        "view": qv(current_query, "view", "home"),
        "variant": qv(current_query, "variant", "A"),
        "lang": qv(current_query, "lang", "zh"),
    }
    if view is not None:
        params["view"] = view
    if variant is not None:
        params["variant"] = variant
    if lang is not None:
        params["lang"] = lang
    return "/?" + "&".join(f"{key}={value}" for key, value in params.items())


def current_view_label(view: str) -> str:
    zh, en = VIEW_META[view]
    return f"{zh} / {en}"


def badge(label: str, kind: str = "soft") -> str:
    return f'<span class="badge {escape(kind)}">{escape(label)}</span>'


def active_lang(query: dict[str, list[str]]) -> str:
    return "en" if qv(query, "lang", "zh") == "en" else "zh"


def copy(lang: str, zh: str, en: str) -> str:
    return en if lang == "en" else zh


def page_tab(current_query: dict[str, list[str]], view: str) -> str:
    zh, en = VIEW_META[view]
    active = qv(current_query, "view", "home") == view
    classes = "tab active" if active else "tab"
    return (
        f'<a class="{classes}" href="{escape(build_link(current_query, view=view))}">'
        f"<span>{escape(zh)}</span><small>{escape(en)}</small></a>"
    )


def render_stage_graph(stages: Iterable[tuple[str, str]], current_stage: str, orientation: str) -> str:
    items = []
    for index, (name, label) in enumerate(stages):
        active = "active" if name == current_stage else "idle"
        arrow = '<span class="arrow">→</span>' if orientation == "row" and index < 4 else ""
        items.append(
            f"""
            <div class="stage {active}">
              <div class="stage-name">{escape(name)}</div>
              <div class="stage-label">{escape(label)}</div>
            </div>
            {arrow}
            """
        )
    cls = f"stage-graph {orientation}"
    return f'<div class="{cls}">' + "".join(items) + "</div>"


def render_jump_map(current_query: dict[str, list[str]]) -> str:
    rows = [
        ("学习工作台", "首页与主入口", "路径与资料库并列，历史和设置退后"),
        ("资料库", "独立视图", "材料列表、素材来源、链接到路径节点"),
        ("学习路径", "主视图", "阶段流、当前节点、下一步、节点详情"),
        ("历史", "辅助视图", "目标版本、路径版本、对话摘要"),
        ("设置", "辅助视图", "语言、密度、未来账号入口"),
    ]
    cells = []
    for title, role, note in rows:
        cells.append(
            f"""
            <article class="jump-card">
              <div class="jump-top">
                <strong>{escape(title)}</strong>
                {badge(role, "info")}
              </div>
              <p>{escape(note)}</p>
            </article>
            """
        )
    return '<section class="panel jump-grid"><h3>页面之间的跳转关系 / Navigation</h3>' + "".join(cells) + "</section>"


def render_common_header(current_query: dict[str, list[str]], *, title: str, subtitle: str) -> str:
    nav = "".join(page_tab(current_query, view) for view in VIEWS)
    return f"""
    <header class="topbar">
      <div class="brand">
        <div class="brand-kicker">学习 Agent / Learning Agent</div>
        <div class="brand-title">{escape(title)}</div>
        <div class="brand-subtitle">{escape(subtitle)}</div>
      </div>
      <nav class="tabs">{nav}</nav>
      <div class="top-actions">
        {badge("中文优先", "accent")}
        {badge("EN secondary", "soft")}
        {badge("throwaway prototype", "warning")}
      </div>
    </header>
    """


def render_workspace_header(current_query: dict[str, list[str]], state) -> str:
    return f"""
    <header class="workspace-header">
      <div class="workspace-brand">
        <div class="brand-kicker">学习 Agent / Learning Agent</div>
        <div class="brand-title">学习工作台 / Workspace</div>
        <div class="brand-subtitle">主页以对话为主视觉，左侧抽屉管理路径、资料、历史和设置。</div>
      </div>
      <div class="workspace-status">
        {badge("中文优先", "accent")}
        {badge("English secondary", "soft")}
        {badge(f"目标：{state.current_target.status}", "soft")}
        <a class="workspace-link" href="{escape(build_link(current_query, view='path'))}">打开学习路径</a>
      </div>
    </header>
    """


def render_simple_sidebar(current_query: dict[str, list[str]], view: str, lang: str) -> str:
    nav_items = [
        ("home", "学习工作台", "Workspace"),
        ("materials", "资料库", "Library"),
        ("path", "学习路径", "Learning Path"),
        ("history", "历史", "History"),
        ("settings", "设置", "Settings"),
    ]
    links = []
    for item_view, zh, en in nav_items:
        active = "active" if view == item_view else ""
        links.append(
            f"""
            <a class="simple-nav-item {active}" href="{escape(build_link(current_query, view=item_view, variant='A'))}">
              <span>{escape(copy(lang, zh, en))}</span>
            </a>
            """
        )
    return f"""
    <aside class="simple-sidebar">
      <div class="simple-brand">
        <div class="simple-logo">LA</div>
        <div>
          <div class="simple-brand-title">{escape(copy(lang, "学习 Agent", "Learning Agent"))}</div>
          <div class="simple-brand-sub">{escape(copy(lang, "个人学习工作台", "Personal workspace"))}</div>
        </div>
      </div>
      <nav class="simple-nav">{''.join(links)}</nav>
      <div class="simple-sidebar-foot">
        <a class="lang-toggle {'active' if lang == 'zh' else ''}" href="{escape(build_link(current_query, lang='zh', variant='A'))}">中文</a>
        <a class="lang-toggle {'active' if lang == 'en' else ''}" href="{escape(build_link(current_query, lang='en', variant='A'))}">EN</a>
      </div>
    </aside>
    """


def render_simple_workspace(state, query: dict[str, list[str]], lang: str) -> str:
    messages = [
        ("agent", copy(lang, "你想先学哪一部分？我可以根据你的目标继续推进。", "What would you like to learn next? I can continue from your current goal.")),
        ("user", copy(lang, "我想先看这个学习系统的结构是否合理。", "I want to check whether this learning system structure feels right.")),
        ("agent", copy(lang, "当前工作台以对话为中心。资料、路径、历史和设置都在左侧进入。", "The workspace is conversation-centered. Library, path, history, and settings are available from the sidebar.")),
    ]
    bubbles = []
    for role, text in messages:
        bubbles.append(
            f"""
            <article class="simple-message {escape(role)}">
              <div class="simple-message-role">{escape('Agent' if role == 'agent' else 'You')}</div>
              <div>{escape(text)}</div>
            </article>
            """
        )
    return f"""
    <section class="simple-page workspace-page">
      <header class="simple-page-head">
        <div>
          <div class="simple-kicker">{escape(copy(lang, "首页", "Home"))}</div>
          <h1>{escape(copy(lang, "学习工作台", "Learning Workspace"))}</h1>
        </div>
        <div class="simple-head-actions">
          <button type="button">{escape(copy(lang, "导入", "Import"))}</button>
          <button type="button">{escape(copy(lang, "导出", "Export"))}</button>
        </div>
      </header>
      <main class="chat-surface">
        <div class="chat-context">
          <div>
            <span>{escape(copy(lang, "当前目标", "Current goal"))}</span>
            <strong>{escape(state.current_target.label)}</strong>
          </div>
          <div>
            <span>{escape(copy(lang, "阶段", "Stage"))}</span>
            <strong>{escape(state.curriculum.current_stage)}</strong>
          </div>
        </div>
        <div class="simple-chat-list">{''.join(bubbles)}</div>
        <div class="simple-composer">
          <div class="simple-input">{escape(copy(lang, "输入问题，继续学习...", "Ask a question to continue learning..."))}</div>
          <button type="button">{escape(copy(lang, "发送", "Send"))}</button>
        </div>
      </main>
      <section class="summary-grid">
        <article class="summary-card">
          <span>{escape(copy(lang, "起点诊断", "Baseline"))}</span>
          <strong>{escape(state.baseline.placement_stage)}</strong>
          <p>{escape(state.baseline.rubric_summary[0])}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "下一次检查", "Next checkpoint"))}</span>
          <strong>{escape(state.curriculum.checkpoint_state)}</strong>
          <p>{escape(copy(lang, "检查点、复习和补救放在学习路径页展开。", "Checkpoint, review, and remediation expand on the path page."))}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "学习记忆", "Learning memory"))}</span>
          <strong>{escape(state.memory.validation_state)}</strong>
          <p>{escape(state.memory.long_term_summary[0])}</p>
        </article>
      </section>
    </section>
    """


def render_simple_materials(state, lang: str) -> str:
    rows = []
    for item in state.provenance.source_materials:
        permissions = ", ".join(item.authorization_scope)
        rows.append(
            f"""
            <article class="simple-row">
              <div>
                <strong>{escape(item.source_material_id)}</strong>
                <span>{escape(item.origin_uri)}</span>
                <span>{escape(copy(lang, "权限", "Permissions"))}: {escape(permissions)}</span>
              </div>
              <div class="simple-row-meta">{escape(item.source_type)} · {escape(item.ingest_status)}</div>
            </article>
            """
        )
    contribution_rows = []
    for record in state.provenance.contribution_records:
        contribution_rows.append(
            f"""
            <article class="simple-row">
              <div>
                <strong>{escape(record.contribution_id)}</strong>
                <span>{escape(" -> ".join(record.transformation_lineage))}</span>
              </div>
              <div class="simple-row-meta">{escape(record.detach_state)} · {record.confidence:.2f}</div>
            </article>
            """
        )
    return f"""
    <section class="simple-page">
      <header class="simple-page-head">
        <div>
          <div class="simple-kicker">{escape(copy(lang, "独立模块", "Standalone module"))}</div>
          <h1>{escape(copy(lang, "资料库", "Library"))}</h1>
        </div>
        <button type="button">{escape(copy(lang, "导入资料", "Import material"))}</button>
      </header>
      <section class="summary-grid">
        <article class="summary-card">
          <span>{escape(copy(lang, "支持来源", "Supported sources"))}</span>
          <strong>PDF / Image / Scan / URL</strong>
          <p>{escape(copy(lang, "资料入口需要覆盖 PRD 中的四种来源。", "The library entry covers the four PRD source types."))}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "知识处理", "Knowledge processing"))}</span>
          <strong>Raw -> Draft -> Canonical</strong>
          <p>{escape(copy(lang, "只展示处理状态，不把工作台变成文件管理器。", "Show processing state without turning the workspace into a file manager."))}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "溯源", "Provenance"))}</span>
          <strong>{state.provenance.attached_count} / {state.provenance.detached_count}</strong>
          <p>{escape(copy(lang, "保留 detach、recompute、confidence 的入口摘要。", "Expose a compact entry for detach, recompute, and confidence."))}</p>
        </article>
      </section>
      <div class="simple-list">{''.join(rows)}</div>
      <section class="simple-subsection">
        <h2>{escape(copy(lang, "贡献记录", "Contribution records"))}</h2>
        <div class="simple-list">{''.join(contribution_rows)}</div>
      </section>
    </section>
    """


def render_simple_path(state, lang: str) -> str:
    stages = [
        ("Foundation", copy(lang, "基础", "Foundation")),
        ("Core", copy(lang, "核心", "Core")),
        ("Application", copy(lang, "应用", "Application")),
        ("Reinforcement", copy(lang, "强化", "Reinforcement")),
        ("Review", copy(lang, "复习", "Review")),
    ]
    nodes = []
    for name, label in stages:
        active = "active" if name == state.curriculum.current_stage else ""
        nodes.append(
            f"""
            <article class="path-node {active}">
              <span>{escape(name)}</span>
              <strong>{escape(label)}</strong>
              <button type="button">{escape(copy(lang, "继续对话", "Continue chat"))}</button>
            </article>
            """
        )
    return f"""
    <section class="simple-page">
      <header class="simple-page-head">
        <div>
          <div class="simple-kicker">{escape(copy(lang, "学习计划", "Plan"))}</div>
          <h1>{escape(copy(lang, "学习路径", "Learning Path"))}</h1>
        </div>
        <div class="path-next">{escape(state.curriculum.next_action)}</div>
      </header>
      <section class="summary-grid">
        <article class="summary-card">
          <span>{escape(copy(lang, "生命周期", "Lifecycle"))}</span>
          <strong>{escape(state.curriculum.lifecycle_state)}</strong>
          <p>{escape(copy(lang, "状态与版本历史分开显示。", "Lifecycle state stays separate from version history."))}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "检查点", "Checkpoint"))}</span>
          <strong>{escape(state.curriculum.checkpoint_state)}</strong>
          <p>{escape(copy(lang, "覆盖、理解、应用通过后才继续。", "Coverage, understanding, and application must pass."))}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "复习 / 补救", "Review / remediation"))}</span>
          <strong>{escape(state.curriculum.review_state)}</strong>
          <p>{escape(copy(lang, "失败先补救，再考虑回退。", "Remediation comes before rollback."))}</p>
        </article>
      </section>
      <div class="path-board">{''.join(nodes)}</div>
    </section>
    """


def render_simple_history(state, lang: str) -> str:
    rows = []
    for record in state.target_revision.revision_history:
        rows.append(
            f"""
            <article class="simple-row">
              <div>
                <strong>{escape(record.mode)}</strong>
                <span>{escape(record.from_label)} -> {escape(record.to_label)}</span>
              </div>
              <div class="simple-row-meta">{escape(record.state)}</div>
            </article>
            """
        )
    version_rows = []
    for version in state.curriculum.version_chain:
        version_rows.append(
            f"""
            <article class="simple-row">
              <div>
                <strong>{escape(version.version_id)}</strong>
                <span>{escape(version.target_label)} · {escape(version.note)}</span>
              </div>
              <div class="simple-row-meta">{escape(version.status)}</div>
            </article>
            """
        )
    audit = state.evaluation.audit_report
    return f"""
    <section class="simple-page">
      <header class="simple-page-head">
        <div>
          <div class="simple-kicker">{escape(copy(lang, "辅助视图", "Secondary view"))}</div>
          <h1>{escape(copy(lang, "历史", "History"))}</h1>
        </div>
      </header>
      <section class="summary-grid">
        <article class="summary-card">
          <span>{escape(copy(lang, "目标修订", "Target revisions"))}</span>
          <strong>{escape(state.target_revision.revision_mode)}</strong>
          <p>{escape(state.target_revision.revision_chain_note)}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "运行事件", "Runtime events"))}</span>
          <strong>{len(state.event_log.entries)}</strong>
          <p>{escape(copy(lang, "事件和 trace 是辅助回看，不进对话主视觉。", "Events and traces are review aids, not the chat surface."))}</p>
        </article>
        <article class="summary-card">
          <span>{escape(copy(lang, "评估", "Evaluation"))}</span>
          <strong>{escape(audit.hardening_status)}</strong>
          <p>{escape(copy(lang, "只展示 release gate 摘要，详细 audit 后置。", "Show release gate summary; keep detailed audit secondary."))}</p>
        </article>
      </section>
      <div class="simple-list">{''.join(rows)}</div>
      <section class="simple-subsection">
        <h2>{escape(copy(lang, "学习路径版本", "Path versions"))}</h2>
        <div class="simple-list">{''.join(version_rows)}</div>
      </section>
    </section>
    """


def render_simple_settings(query: dict[str, list[str]], state, lang: str) -> str:
    memory_count = len(state.memory.entries)
    return f"""
    <section class="simple-page">
      <header class="simple-page-head">
        <div>
          <div class="simple-kicker">{escape(copy(lang, "偏好", "Preferences"))}</div>
          <h1>{escape(copy(lang, "设置", "Settings"))}</h1>
        </div>
      </header>
      <div class="settings-grid">
        <div class="setting-line">
          <div>
            <strong>{escape(copy(lang, "界面语言", "Interface language"))}</strong>
            <span>{escape(copy(lang, "切换整个界面的显示语言", "Switch the full interface language"))}</span>
          </div>
          <div class="simple-segment">
            <a class="{'active' if lang == 'zh' else ''}" href="{escape(build_link(query, lang='zh', variant='A'))}">中文</a>
            <a class="{'active' if lang == 'en' else ''}" href="{escape(build_link(query, lang='en', variant='A'))}">EN</a>
          </div>
        </div>
        <div class="setting-line">
          <div>
            <strong>{escape(copy(lang, "导入 / 导出", "Import / Export"))}</strong>
            <span>{escape(copy(lang, "保留入口，复杂流程后置", "Keep entry points; advanced flow later"))}</span>
          </div>
          <button type="button">{escape(copy(lang, "管理", "Manage"))}</button>
        </div>
        <div class="setting-line">
          <div>
            <strong>{escape(copy(lang, "学习记忆", "Learning memory"))}</strong>
            <span>{escape(copy(lang, "查看、纠正、删除、隔离长期记忆", "View, correct, delete, and isolate long-term memory"))}</span>
          </div>
          <div class="simple-row-meta">{memory_count} · {escape(state.memory.validation_state)}</div>
        </div>
        <div class="setting-line">
          <div>
            <strong>{escape(copy(lang, "数据保留", "Data lifecycle"))}</strong>
            <span>{escape(copy(lang, "来源、草稿、正式知识和记忆使用不同保留规则", "Sources, drafts, canonical knowledge, and memory use distinct lifecycle rules"))}</span>
          </div>
          <button type="button">{escape(copy(lang, "查看", "View"))}</button>
        </div>
        <div class="setting-line">
          <div>
            <strong>{escape(copy(lang, "运行策略", "Runtime policy"))}</strong>
            <span>{escape(copy(lang, "阈值、复习频率、token budget 作为摘要显示", "Thresholds, review cadence, and token budget stay as summaries"))}</span>
          </div>
          <button type="button">{escape(copy(lang, "策略", "Policy"))}</button>
        </div>
      </div>
    </section>
    """


def render_simple_shell(state, query: dict[str, list[str]], view: str) -> str:
    lang = active_lang(query)
    if view == "materials":
        content = render_simple_materials(state, lang)
    elif view == "path":
        content = render_simple_path(state, lang)
    elif view == "history":
        content = render_simple_history(state, lang)
    elif view == "settings":
        content = render_simple_settings(query, state, lang)
    else:
        content = render_simple_workspace(state, query, lang)
    return f"""
    <main class="simple-shell">
      {render_simple_sidebar(query, view, lang)}
      <div class="simple-content">{content}</div>
    </main>
    """


def render_workspace_home(state, current_query: dict[str, list[str]]) -> str:
    materials = state.provenance.source_materials
    current_material = materials[0]
    conversation = [
        ("system", "你现在在学习工作台。先看左侧抽屉，再继续对话。"),
        ("user", "我想把学习路径和资料放在更清楚的位置。"),
        ("assistant", "我会把主视觉放在对话区，路径收进左侧抽屉，资料做独立摘要。"),
        ("assistant", f"当前目标是：{state.current_target.label}。下一步可以继续问我一个更具体的问题。"),
    ]
    message_nodes = []
    for role, text in conversation:
        message_nodes.append(
            f"""
            <article class="bubble {escape(role)}">
              <div class="bubble-role">{escape(role)}</div>
              <div class="bubble-text">{escape(text)}</div>
            </article>
            """
        )

    return f"""
    <section class="workspace-frame">
      <aside class="drawer-rail">
        <details class="drawer" open>
          <summary>
            <span>学习路径</span>
            <small>路径卡片</small>
          </summary>
          <div class="drawer-body">
            <div class="drawer-card">
              <div class="drawer-kicker">当前阶段 / Current stage</div>
              {render_stage_graph((("Foundation", "基础"), ("Core", "核心"), ("Application", "应用"), ("Reinforcement", "强化"), ("Review", "复习")), state.curriculum.current_stage, "column")}
              <div class="drawer-note">点开后进入完整学习路径页，路径节点可继续下面的对话。</div>
              <a class="drawer-link" href="{escape(build_link(current_query, view='path'))}">查看完整学习路径</a>
            </div>
          </div>
        </details>

        <details class="drawer" open>
          <summary>
            <span>资料库</span>
            <small>摘要区</small>
          </summary>
          <div class="drawer-body">
            <div class="drawer-card">
              <div class="drawer-kicker">当前资料 / Material summary</div>
              <div class="drawer-title">{escape(current_material.source_material_id)}</div>
              <div class="drawer-line">{escape(current_material.source_type)} · {escape(current_material.ingest_status)}</div>
              <div class="drawer-line">{escape(current_material.origin_uri)}</div>
              <a class="drawer-link" href="{escape(build_link(current_query, view='materials'))}">打开资料库</a>
            </div>
          </div>
        </details>

        <details class="drawer">
          <summary>
            <span>历史</span>
            <small>辅助</small>
          </summary>
          <div class="drawer-body">
            <div class="drawer-card">
              <div class="drawer-kicker">最近变化</div>
              <div class="drawer-line">目标修订 · {escape(state.target_revision.revision_mode)}</div>
              <div class="drawer-line">事件数 · {len(state.event_log.entries)}</div>
              <a class="drawer-link" href="{escape(build_link(current_query, view='history'))}">查看历史</a>
            </div>
          </div>
        </details>

        <details class="drawer">
          <summary>
            <span>设置</span>
            <small>辅助</small>
          </summary>
          <div class="drawer-body">
            <div class="drawer-card">
              <div class="drawer-kicker">显示偏好</div>
              <div class="drawer-line">中文优先，英文可切换</div>
              <div class="drawer-line">当前密度：中等</div>
              <a class="drawer-link" href="{escape(build_link(current_query, view='settings'))}">打开设置</a>
            </div>
          </div>
        </details>
      </aside>

      <main class="workspace-main">
        <section class="conversation-panel">
          <div class="conversation-top">
            <div>
              <div class="eyebrow">对话主视觉 / Primary surface</div>
              <h1>继续学习对话</h1>
              <p>页面主体只有一件事：让你继续和学习 Agent 对话。路径与资料在左侧抽屉里，不抢主视觉。</p>
            </div>
            <div class="conversation-meta">
              {badge(f"当前目标：{state.current_target.label}", "accent")}
              {badge(f"阶段：{state.curriculum.current_stage}", "info")}
              {badge("左侧抽屉", "soft")}
            </div>
          </div>

          <div class="conversation-stream">
            {''.join(message_nodes)}
          </div>

          <div class="composer">
            <div class="composer-field">输入你现在想学什么，或者直接问“下一步做什么？”</div>
            <div class="composer-actions">
              <span class="composer-chip">继续对话</span>
              <span class="composer-chip">查看路径节点</span>
              <span class="composer-chip">切换资料</span>
            </div>
          </div>
        </section>

        <section class="status-band">
          <div>
            <div class="status-label">当前目标</div>
            <div class="status-value">{escape(state.current_target.label)}</div>
          </div>
          <div>
            <div class="status-label">当前阶段</div>
            <div class="status-value">{escape(state.curriculum.current_stage)}</div>
          </div>
          <div>
            <div class="status-label">下一步</div>
            <div class="status-value">{escape(state.curriculum.next_action)}</div>
          </div>
        </section>
      </main>
    </section>
    """


def render_home_cards(state, current_query: dict[str, list[str]]) -> str:
    materials = state.provenance.source_materials
    current_material = materials[0]
    return f"""
    <section class="panel tile">
      <div class="tile-head">
        <h3>学习工作台摘要 / Workspace summary</h3>
        {badge("compact", "soft")}
      </div>
      <p>首页是对话主视觉，左侧抽屉管理路径、资料、历史和设置。</p>
      <ul>
        <li>当前目标: {escape(state.current_target.label)}</li>
        <li>当前阶段: {escape(state.curriculum.current_stage)}</li>
        <li>资料库摘要: {escape(current_material.source_type)} · {escape(current_material.ingest_status)}</li>
      </ul>
      <div class="chip-row">
        <a class="badge" href="{escape(build_link(current_query, view='path'))}">学习路径</a>
        <a class="badge" href="{escape(build_link(current_query, view='materials'))}">资料库</a>
      </div>
    </section>
    """


def render_materials_view(state) -> str:
    source_cards = []
    for item in state.provenance.source_materials:
        source_cards.append(
            f"""
            <article class="list-row">
              <div>
                <div class="row-title">{escape(item.source_material_id)}</div>
                <div class="row-subtitle">{escape(item.source_type)} · {escape(item.ingest_status)}</div>
              </div>
              <div class="row-meta">
                <div>{escape(item.origin_uri)}</div>
                <div>{escape(item.raw_location)}</div>
              </div>
            </article>
            """
        )

    selected = state.provenance.source_materials[0]
    return f"""
    <section class="panel view-grid">
      <div>
        <div class="eyebrow">资料库 / 独立视图</div>
        <h2>我的资料 / My Materials</h2>
        <p>这里是独立模块，不只是首页里的一个侧栏。它管理来源、摘要、使用状态和跳回路径节点的能力。</p>
        <div class="stack">{''.join(source_cards)}</div>
      </div>
      <aside class="panel inset">
        <div class="inset-title">选中文件 / Selected</div>
        <h3>{escape(selected.source_material_id)}</h3>
        <ul>
          <li>类型: {escape(selected.source_type)}</li>
          <li>状态: {escape(selected.ingest_status)}</li>
          <li>默认展开: 列表，详情折叠</li>
          <li>适合跳转到: 学习路径节点</li>
        </ul>
      </aside>
    </section>
    """


def render_path_view(state) -> str:
    stages = [
        ("Foundation", "打地基"),
        ("Core", "核心概念"),
        ("Application", "应用迁移"),
        ("Reinforcement", "巩固"),
        ("Review", "复习"),
    ]
    version_rows = []
    for version in state.curriculum.version_chain:
        version_rows.append(
            f"""
            <article class="timeline-card">
              <div class="tile-head">
                <strong>{escape(version.version_id)}</strong>
                {badge(version.status, "info")}
              </div>
              <p>{escape(version.note)}</p>
              <div class="small">parent: {escape(version.parent_version_id or "none")}</div>
            </article>
            """
        )
    return f"""
    <section class="path-hero">
      <div class="panel path-main">
        <div class="eyebrow">学习路径 / Main view</div>
        <h2>学习路径图要是主视觉</h2>
        <p>这个页面只做一件事：把路径、节点、当前所在位置和下一步讲清楚。</p>
        {render_stage_graph(stages, state.curriculum.current_stage, "row")}
      </div>
      <aside class="panel path-side">
        <h3>当前节点 / Node</h3>
        <div class="node-box">
          <div>{escape(state.curriculum.current_stage)}</div>
          <div>{escape(state.curriculum.next_action)}</div>
        </div>
        <div class="small">默认状态：路径图展开，节点详情折叠，只有选中节点时展开。</div>
      </aside>
    </section>
    <section class="panel stack">
      <h3>路径版本 / Versions</h3>
      <div class="grid-2">{''.join(version_rows)}</div>
    </section>
    """


def render_history_view(state) -> str:
    revision_rows = []
    for record in state.target_revision.revision_history:
        revision_rows.append(
            f"""
            <article class="timeline-card">
              <div class="tile-head">
                <strong>{escape(record.mode)}</strong>
                {badge(record.state, "warning")}
              </div>
              <div>{escape(record.from_label)} → {escape(record.to_label)}</div>
              <div class="small">{escape(record.rationale)}</div>
            </article>
            """
        )

    events = []
    for event in state.event_log.entries[-6:]:
        events.append(
            f"""
            <article class="timeline-card">
              <div class="tile-head">
                <strong>{escape(event.title)}</strong>
                {badge(event.severity, "info")}
              </div>
              <div class="small">{escape(event.event_type)} · {escape(event.actor)} · {escape(event.summary)}</div>
            </article>
            """
        )
    return f"""
    <section class="panel">
      <div class="eyebrow">历史 / 辅助视图</div>
      <h2>历史不抢主视觉</h2>
      <p>这里保留目标版本、学习路径版本和对话摘要，但只做辅助回看。</p>
      <div class="grid-2">
        <div>
          <h3>目标版本 / Target history</h3>
          <div class="stack">{''.join(revision_rows)}</div>
        </div>
        <div>
          <h3>系统事件 / Event archive</h3>
          <div class="stack">{''.join(events)}</div>
        </div>
      </div>
    </section>
    """


def render_settings_view(state) -> str:
    toggles = [
        ("语言 / Language", "中文优先，允许英文切换", "辅助视图"),
        ("布局密度 / Density", "学习工作台更宽松，辅助视图更紧凑", "默认中等"),
        ("导入 / Export", "先保留入口，不做复杂流程", "后置"),
        ("账号 / Account", "未来登录入口，只保留占位", "后置"),
    ]
    rows = []
    for title, desc, status in toggles:
        rows.append(
            f"""
            <article class="timeline-card">
              <div class="tile-head">
                <strong>{escape(title)}</strong>
                {badge(status, "soft")}
              </div>
              <div>{escape(desc)}</div>
            </article>
            """
        )
    return f"""
    <section class="panel settings-layout">
      <div>
        <div class="eyebrow">设置 / 辅助视图</div>
        <h2>设置应该轻，不该像系统控制台</h2>
        <p>只放语言、密度、未来账号入口和少量展示偏好，不放复杂实现细节。</p>
        <div class="stack">{''.join(rows)}</div>
      </div>
      <aside class="panel inset">
        <div class="inset-title">后置项 / Deferred</div>
        <ul>
          <li>登录</li>
          <li>多用户</li>
          <li>复杂导入 / 导出</li>
          <li>深 provenance 图</li>
          <li>复杂 audit 细节</li>
        </ul>
      </aside>
    </section>
    """


def render_layout(state, query: dict[str, list[str]]) -> str:
    variant = qv(query, "variant", "A")
    view = qv(query, "view", "home")
    if variant not in VARIANTS:
        variant = "A"
    if view not in VIEWS:
        view = "home"

    top = render_common_header(
        query,
        title=f"{current_view_label(view)} - 结构原型 / IA Prototype",
        subtitle="学习工作台默认首页；资料库独立；学习路径主视觉；历史和设置辅助。",
    )

    if view == "home":
        content = render_home_cards(state, query)
    elif view == "materials":
        content = render_materials_view(state)
    elif view == "path":
        content = render_path_view(state)
    elif view == "history":
        content = render_history_view(state)
    else:
        content = render_settings_view(state)

    if variant == "A":
        body = f"""
        <main class="variant-shell variant-a">
          {render_simple_shell(state, query, view)}
        </main>
        """
    elif variant == "B":
        body = f"""
        <main class="variant-shell variant-b">
          {top}
          <section class="panel deck-note dramatic">
            <div>
              <div class="eyebrow">Variant B</div>
              <h2>路径优先 / Path theatrical</h2>
              <p>把学习路径拉到整个画布的中心，让它比首页更像主角。</p>
            </div>
            <div class="deck-meta">
              {badge("主视觉最大化", "accent")}
              {badge("工作台仍是首页", "info")}
              {badge("侧边信息压缩", "soft")}
            </div>
          </section>
          <section class="variant-grid-b">
            <div class="b-hero">{render_path_view(state)}</div>
            <div class="b-stack">
              <section class="panel compact">{render_home_cards(state, query)}</section>
              <section class="panel compact">{render_jump_map(query)}</section>
            </div>
          </section>
        </main>
        """
    else:
        body = f"""
        <main class="variant-shell variant-c">
          {top}
          <section class="panel deck-note muted">
            <div>
              <div class="eyebrow">Variant C</div>
              <h2>左侧导航 / App shell</h2>
              <p>更像应用壳：左侧是导航，中央是主内容，右侧是轻量信息检查器。</p>
            </div>
            <div class="deck-meta">
              {badge("路由感更强", "accent")}
              {badge("适合多页面", "info")}
              {badge("但不够戏剧化", "soft")}
            </div>
          </section>
          <section class="variant-grid-c">
            <nav class="rail panel">
              <div class="rail-title">页面 / Pages</div>
              <a href="{escape(build_link(query, view='home'))}">工作台</a>
              <a href="{escape(build_link(query, view='materials'))}">资料库</a>
              <a href="{escape(build_link(query, view='path'))}">学习路径</a>
              <a href="{escape(build_link(query, view='history'))}">历史</a>
              <a href="{escape(build_link(query, view='settings'))}">设置</a>
            </nav>
            <div class="c-main">{content}</div>
            <aside class="c-side">
              <section class="panel compact">
                <h3>页面之间的跳转关系</h3>
                <p>此变体把 jump map 变成常驻 inspector。</p>
                {render_jump_map(query)}
              </section>
            </aside>
          </section>
        </main>
        """

    switcher = ""
    if variant != "A":
        switcher = f"""
        <div class="floating-switcher" aria-label="Prototype variant switcher">
          <a href="{escape(build_link(query, variant=VARIANTS[(VARIANTS.index(variant) - 1) % len(VARIANTS)]))}" aria-label="Previous variant">←</a>
          <span class="current">{escape(variant)} — {escape({"A": "工作台优先", "B": "路径剧场", "C": "应用壳"}[variant])}</span>
          <a href="{escape(build_link(query, variant=VARIANTS[(VARIANTS.index(variant) + 1) % len(VARIANTS)]))}" aria-label="Next variant">→</a>
        </div>
        """

    return f"""
    <!doctype html>
    <html lang="zh-CN">
      <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Learning Agent IA Prototype</title>
        <style>
          :root {{
            --bg: #f4efe7;
            --panel: rgba(255, 255, 255, 0.8);
            --panel-strong: rgba(255, 255, 255, 0.92);
            --text: #18212f;
            --muted: #5f6d7e;
            --line: rgba(24, 33, 47, 0.12);
            --shadow: 0 22px 60px rgba(21, 30, 41, 0.1);
            --accent: #0e8b8d;
            --accent-2: #d56f31;
            --soft: #ece5d8;
            --warning: #8c5a19;
            --radius: 24px;
            --radius-sm: 16px;
            --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            --sans: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
          }}

          * {{ box-sizing: border-box; }}

          body {{
            margin: 0;
            color: var(--text);
            font-family: var(--sans);
            background:
              radial-gradient(circle at top left, rgba(14, 139, 141, 0.12), transparent 28%),
              radial-gradient(circle at top right, rgba(213, 111, 49, 0.1), transparent 24%),
              linear-gradient(180deg, #fbf8f2 0%, var(--bg) 100%);
          }}

          body.variant-a {{
            --bg: #eef2f6;
            --panel: #ffffff;
            --panel-strong: #f7f9fc;
            --text: #111827;
            --muted: #667085;
            --line: #d9e0ea;
            --shadow: 0 18px 46px rgba(16, 24, 40, 0.08);
            --accent: #187a72;
            --accent-2: #315f9d;
            --soft: #eef3f7;
            --warning: #8b5e16;
            background: linear-gradient(180deg, #f7f9fc 0%, #eef2f6 100%);
          }}

          body.variant-b {{
            --bg: #0f1726;
            --panel: rgba(13, 21, 37, 0.8);
            --panel-strong: rgba(18, 28, 47, 0.94);
            --text: #f3f7ff;
            --muted: #9fb1c7;
            --line: rgba(159, 177, 199, 0.16);
            --shadow: 0 28px 80px rgba(0, 0, 0, 0.34);
            --accent: #6ee7c8;
            --accent-2: #f2c879;
            --soft: rgba(255, 255, 255, 0.06);
            --warning: #ffbe7a;
            background:
              radial-gradient(circle at top left, rgba(110, 231, 200, 0.16), transparent 28%),
              radial-gradient(circle at bottom right, rgba(242, 200, 121, 0.14), transparent 24%),
              linear-gradient(180deg, #07101c 0%, #0f1726 100%);
          }}

          body.variant-c {{
            --bg: #f6f7fb;
            --panel: rgba(255, 255, 255, 0.78);
            --panel-strong: rgba(255, 255, 255, 0.95);
            --text: #121822;
            --muted: #59697a;
            --line: rgba(18, 24, 34, 0.1);
            --shadow: 0 20px 55px rgba(20, 27, 36, 0.08);
            --accent: #c4472f;
            --accent-2: #2d6df6;
            --soft: #eef1f8;
            --warning: #825000;
            background:
              linear-gradient(180deg, #f9fafc 0%, #f3f5fa 100%);
          }}

          a {{
            color: inherit;
            text-decoration: none;
          }}

          .page {{
            max-width: 1540px;
            margin: 0 auto;
            padding: 24px 18px 88px;
          }}

          .topbar {{
            display: grid;
            grid-template-columns: minmax(260px, 1.2fr) minmax(280px, 1.4fr) auto;
            gap: 14px;
            align-items: start;
            margin-bottom: 16px;
          }}

          .brand, .panel {{
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: var(--radius);
            box-shadow: var(--shadow);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
          }}

          .brand {{
            padding: 18px 20px;
          }}

          .brand-kicker, .eyebrow {{
            text-transform: uppercase;
            letter-spacing: 0.14em;
            font-size: 12px;
            color: var(--muted);
            margin-bottom: 6px;
          }}

          .brand-title {{
            font-size: 28px;
            line-height: 1.05;
            font-weight: 800;
          }}

          .brand-subtitle {{
            margin-top: 8px;
            color: var(--muted);
            line-height: 1.55;
          }}

          .tabs {{
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 8px;
          }}

          .tab {{
            display: grid;
            gap: 4px;
            padding: 14px 12px;
            border-radius: 18px;
            background: var(--panel);
            border: 1px solid var(--line);
            text-align: left;
          }}

          .tab.active {{
            background: linear-gradient(180deg, var(--panel-strong), var(--panel));
            border-color: color-mix(in srgb, var(--accent) 46%, var(--line));
          }}

          .tab span {{
            font-weight: 700;
          }}

          .tab small {{
            color: var(--muted);
          }}

          .top-actions {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            justify-content: flex-end;
          }}

          .badge {{
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 7px 11px;
            font-size: 12px;
            line-height: 1;
            border: 1px solid var(--line);
            background: var(--soft);
            white-space: nowrap;
          }}

          .badge.accent {{
            background: color-mix(in srgb, var(--accent) 15%, var(--soft));
            border-color: color-mix(in srgb, var(--accent) 30%, var(--line));
          }}

          .badge.info {{
            background: color-mix(in srgb, var(--accent-2) 14%, var(--soft));
          }}

          .badge.warning {{
            background: color-mix(in srgb, var(--warning) 14%, var(--soft));
          }}

          .hero-card {{
            display: grid;
            grid-template-columns: minmax(0, 1.05fr) minmax(360px, 0.95fr);
            gap: 16px;
            padding: 22px;
            margin-bottom: 14px;
          }}

          h1, h2, h3, p {{
            margin-top: 0;
          }}

          h1 {{
            font-size: clamp(30px, 4vw, 56px);
            line-height: 0.98;
            margin-bottom: 10px;
          }}

          h2 {{
            font-size: clamp(22px, 2.5vw, 34px);
            margin-bottom: 10px;
          }}

          p {{
            color: var(--muted);
            line-height: 1.7;
          }}

          .chip-row, .deck-meta {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
          }}

          .hero-visual .inset {{
            height: 100%;
            padding: 18px;
          }}

          .inset-title {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            color: var(--muted);
            margin-bottom: 12px;
          }}

          .stage-graph {{
            display: flex;
            gap: 10px;
            align-items: stretch;
            flex-wrap: wrap;
          }}

          .stage-graph.column {{
            flex-direction: column;
          }}

          .stage {{
            flex: 1 1 0;
            min-width: 110px;
            padding: 14px;
            border-radius: 18px;
            background: linear-gradient(180deg, var(--panel-strong), var(--panel));
            border: 1px solid var(--line);
          }}

          .stage.active {{
            border-color: color-mix(in srgb, var(--accent) 55%, var(--line));
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.08);
          }}

          .stage-name {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            color: var(--muted);
            margin-bottom: 8px;
          }}

          .stage-label {{
            font-size: 18px;
            font-weight: 750;
          }}

          .arrow {{
            align-self: center;
            color: var(--muted);
            font-size: 20px;
          }}

          .mini-note, .small {{
            color: var(--muted);
            font-size: 13px;
            line-height: 1.55;
          }}

          .grid-3 {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 14px;
            margin-bottom: 14px;
          }}

          .tile, .compact, .jump-card, .timeline-card {{
            padding: 18px;
            border-radius: var(--radius);
            border: 1px solid var(--line);
            background: var(--panel);
          }}

          .tile-head, .jump-top {{
            display: flex;
            justify-content: space-between;
            gap: 10px;
            align-items: center;
            margin-bottom: 10px;
          }}

          .split-note {{
            display: flex;
            justify-content: space-between;
            gap: 18px;
            padding: 18px 20px;
            align-items: center;
            margin-bottom: 16px;
          }}

          .history-strip {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
          }}

          .history-chip {{
            padding: 8px 10px;
            border-radius: 999px;
            border: 1px solid var(--line);
            background: var(--soft);
            font-size: 12px;
          }}

          .jump-grid {{
            display: grid;
            gap: 10px;
          }}

          .jump-grid .jump-card p {{
            margin-bottom: 0;
          }}

          .variant-grid-a {{
            display: grid;
            grid-template-columns: minmax(0, 1.45fr) minmax(320px, 0.68fr);
            gap: 14px;
          }}

          .main-column, .side-column, .b-stack, .c-side {{
            display: grid;
            gap: 14px;
          }}

          .view-grid, .settings-layout, .path-hero {{
            display: grid;
            grid-template-columns: minmax(0, 1.2fr) minmax(300px, 0.7fr);
            gap: 14px;
          }}

          .stack {{
            display: grid;
            gap: 12px;
          }}

          .simple-shell {{
            display: grid;
            grid-template-columns: 248px minmax(0, 1fr);
            min-height: calc(100vh - 112px);
            border: 1px solid var(--line);
            border-radius: 14px;
            overflow: hidden;
            background: var(--panel);
            box-shadow: var(--shadow);
          }}

          .simple-sidebar {{
            display: flex;
            flex-direction: column;
            border-right: 1px solid var(--line);
            background: #f8fafc;
            min-height: 100%;
          }}

          .simple-brand {{
            display: flex;
            gap: 12px;
            align-items: center;
            padding: 20px;
            border-bottom: 1px solid var(--line);
          }}

          .simple-logo {{
            width: 36px;
            height: 36px;
            border-radius: 8px;
            display: grid;
            place-items: center;
            color: #ffffff;
            background: linear-gradient(135deg, var(--accent), var(--accent-2));
            font-weight: 800;
            font-size: 13px;
          }}

          .simple-brand-title {{
            font-weight: 760;
            line-height: 1.2;
          }}

          .simple-brand-sub {{
            margin-top: 3px;
            color: var(--muted);
            font-size: 12px;
          }}

          .simple-nav {{
            display: grid;
            gap: 4px;
            padding: 12px;
          }}

          .simple-nav-item {{
            display: flex;
            align-items: center;
            min-height: 42px;
            padding: 0 12px;
            border-radius: 8px;
            color: #344054;
            font-weight: 650;
            border: 1px solid transparent;
          }}

          .simple-nav-item.active {{
            color: var(--accent);
            background: #ffffff;
            border-color: var(--line);
            box-shadow: 0 6px 16px rgba(16, 24, 40, 0.05);
          }}

          .simple-sidebar-foot {{
            margin-top: auto;
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 6px;
            padding: 12px;
            border-top: 1px solid var(--line);
          }}

          .lang-toggle {{
            min-height: 34px;
            display: grid;
            place-items: center;
            border-radius: 8px;
            color: var(--muted);
            background: #eef3f7;
          }}

          .lang-toggle.active {{
            color: #ffffff;
            background: var(--accent);
          }}

          .simple-content {{
            min-width: 0;
            background: #ffffff;
          }}

          .simple-page {{
            padding: 28px;
            display: grid;
            gap: 20px;
          }}

          .simple-page-head {{
            display: flex;
            justify-content: space-between;
            gap: 16px;
            align-items: flex-start;
            padding-bottom: 18px;
            border-bottom: 1px solid var(--line);
          }}

          .simple-kicker {{
            color: var(--muted);
            font-size: 12px;
            font-weight: 700;
          }}

          .simple-page h1 {{
            margin: 4px 0 0;
            font-size: 28px;
            line-height: 1.2;
            letter-spacing: 0;
          }}

          .simple-head-actions {{
            display: flex;
            gap: 8px;
          }}

          button {{
            min-height: 36px;
            padding: 0 14px;
            border-radius: 8px;
            border: 1px solid var(--line);
            color: var(--text);
            background: #ffffff;
            font: inherit;
            font-weight: 650;
          }}

          .chat-surface {{
            display: grid;
            grid-template-rows: auto 1fr auto;
            min-height: 650px;
            border: 1px solid var(--line);
            border-radius: 10px;
            background: #fbfcfe;
            overflow: hidden;
          }}

          .chat-context {{
            display: flex;
            gap: 22px;
            padding: 14px 18px;
            border-bottom: 1px solid var(--line);
            background: #ffffff;
          }}

          .chat-context div {{
            display: grid;
            gap: 2px;
          }}

          .chat-context span {{
            color: var(--muted);
            font-size: 12px;
          }}

          .chat-context strong {{
            font-size: 13px;
            font-weight: 760;
          }}

          .simple-chat-list {{
            display: grid;
            align-content: start;
            gap: 12px;
            padding: 22px;
          }}

          .simple-message {{
            max-width: 720px;
            padding: 14px 16px;
            border: 1px solid var(--line);
            border-radius: 10px;
            background: #ffffff;
            line-height: 1.65;
          }}

          .simple-message.user {{
            margin-left: auto;
            background: #eef7f6;
            border-color: #c9e6e2;
          }}

          .simple-message-role {{
            color: var(--muted);
            font-size: 12px;
            margin-bottom: 6px;
            font-weight: 700;
          }}

          .simple-composer {{
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            gap: 10px;
            padding: 14px;
            border-top: 1px solid var(--line);
            background: #ffffff;
          }}

          .simple-input {{
            min-height: 40px;
            display: flex;
            align-items: center;
            padding: 0 12px;
            border: 1px solid var(--line);
            border-radius: 8px;
            color: var(--muted);
            background: #f8fafc;
          }}

          .simple-list {{
            display: grid;
            border: 1px solid var(--line);
            border-radius: 10px;
            overflow: hidden;
          }}

          .summary-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
          }}

          .summary-card {{
            display: grid;
            gap: 7px;
            padding: 14px 16px;
            border: 1px solid var(--line);
            border-radius: 10px;
            background: #ffffff;
          }}

          .summary-card span {{
            color: var(--muted);
            font-size: 12px;
            font-weight: 700;
          }}

          .summary-card strong {{
            font-size: 15px;
            line-height: 1.35;
          }}

          .summary-card p {{
            margin: 0;
            color: var(--muted);
            font-size: 13px;
            line-height: 1.55;
          }}

          .simple-subsection {{
            display: grid;
            gap: 12px;
          }}

          .simple-subsection h2 {{
            margin: 0;
            font-size: 18px;
            line-height: 1.3;
          }}

          .simple-row {{
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            gap: 16px;
            align-items: center;
            padding: 16px 18px;
            border-bottom: 1px solid var(--line);
            background: #ffffff;
          }}

          .simple-row:last-child {{
            border-bottom: 0;
          }}

          .simple-row div:first-child {{
            display: grid;
            gap: 4px;
          }}

          .simple-row span,
          .simple-row-meta {{
            color: var(--muted);
            font-size: 13px;
          }}

          .path-board {{
            display: grid;
            gap: 12px;
          }}

          .path-node {{
            display: grid;
            grid-template-columns: 160px minmax(0, 1fr) auto;
            gap: 14px;
            align-items: center;
            padding: 16px 18px;
            border: 1px solid var(--line);
            border-radius: 10px;
            background: #ffffff;
          }}

          .path-node.active {{
            border-color: #a7d6cf;
            background: #f1faf8;
          }}

          .path-node span {{
            color: var(--muted);
            font-size: 13px;
          }}

          .path-next {{
            max-width: 420px;
            color: var(--muted);
            line-height: 1.5;
            text-align: right;
          }}

          .settings-grid {{
            display: grid;
            gap: 12px;
          }}

          .setting-line {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            padding: 16px 18px;
            border: 1px solid var(--line);
            border-radius: 10px;
            background: #ffffff;
          }}

          .setting-line div:first-child {{
            display: grid;
            gap: 5px;
          }}

          .setting-line span {{
            color: var(--muted);
            font-size: 13px;
          }}

          .simple-segment {{
            display: flex;
            padding: 4px;
            border-radius: 8px;
            background: #eef3f7;
          }}

          .simple-segment a {{
            min-width: 48px;
            min-height: 30px;
            display: grid;
            place-items: center;
            border-radius: 6px;
            color: var(--muted);
          }}

          .simple-segment a.active {{
            color: #ffffff;
            background: var(--accent);
          }}

          .workspace-header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 16px;
            margin-bottom: 16px;
            padding: 18px 20px;
            border-radius: var(--radius);
            border: 1px solid var(--line);
            background: var(--panel);
            box-shadow: var(--shadow);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
          }}

          .workspace-status {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            justify-content: flex-end;
          }}

          .workspace-link {{
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 7px 11px;
            border: 1px solid var(--line);
            background: color-mix(in srgb, var(--accent) 14%, var(--soft));
            font-size: 12px;
            white-space: nowrap;
          }}

          .workspace-frame {{
            display: grid;
            grid-template-columns: minmax(280px, 330px) minmax(0, 1fr);
            gap: 16px;
            align-items: start;
          }}

          .drawer-rail {{
            display: grid;
            gap: 12px;
            position: sticky;
            top: 14px;
          }}

          .drawer {{
            border-radius: 20px;
            border: 1px solid var(--line);
            background: var(--panel);
            box-shadow: var(--shadow);
            overflow: clip;
          }}

          .drawer summary {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            padding: 16px 18px;
            cursor: pointer;
            list-style: none;
            font-weight: 750;
          }}

          .drawer summary::-webkit-details-marker {{
            display: none;
          }}

          .drawer[open] summary {{
            border-bottom: 1px solid var(--line);
            background: linear-gradient(180deg, var(--panel-strong), var(--panel));
          }}

          .drawer summary small {{
            color: var(--muted);
            font-weight: 600;
          }}

          .drawer-body {{
            padding: 16px 18px 18px;
          }}

          .drawer-card {{
            display: grid;
            gap: 10px;
            padding: 14px;
            border-radius: 18px;
            border: 1px solid var(--line);
            background: linear-gradient(180deg, color-mix(in srgb, var(--panel-strong) 90%, transparent), var(--panel));
          }}

          .drawer-kicker {{
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            color: var(--muted);
          }}

          .drawer-title {{
            font-size: 18px;
            font-weight: 760;
          }}

          .drawer-line {{
            color: var(--muted);
            line-height: 1.5;
            font-size: 13px;
          }}

          .drawer-note {{
            color: var(--muted);
            font-size: 12px;
            line-height: 1.55;
          }}

          .drawer-link {{
            display: inline-flex;
            width: fit-content;
            align-items: center;
            border-radius: 999px;
            padding: 8px 12px;
            border: 1px solid var(--line);
            background: color-mix(in srgb, var(--accent-2) 14%, var(--soft));
            font-size: 12px;
          }}

          .workspace-main {{
            display: grid;
            gap: 14px;
          }}

          .conversation-panel {{
            padding: 24px;
            border-radius: 28px;
            border: 1px solid var(--line);
            background:
              linear-gradient(180deg, rgba(11, 18, 31, 0.9), rgba(8, 13, 24, 0.94)),
              radial-gradient(circle at top right, rgba(94, 226, 213, 0.06), transparent 30%);
            box-shadow: var(--shadow);
            min-height: 720px;
          }}

          .conversation-top {{
            display: flex;
            justify-content: space-between;
            gap: 18px;
            align-items: flex-start;
            margin-bottom: 18px;
          }}

          .conversation-top h1 {{
            margin-bottom: 8px;
            letter-spacing: -0.04em;
          }}

          .conversation-top p {{
            max-width: 72ch;
          }}

          .conversation-meta {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            justify-content: flex-end;
          }}

          .conversation-stream {{
            display: grid;
            gap: 12px;
          }}

          .bubble {{
            max-width: min(760px, 84%);
            padding: 16px 18px;
            border-radius: 20px;
            border: 1px solid var(--line);
            background: rgba(255, 255, 255, 0.04);
          }}

          .bubble.system {{
            max-width: 72%;
            background: linear-gradient(180deg, rgba(94, 226, 213, 0.08), rgba(255, 255, 255, 0.03));
          }}

          .bubble.user {{
            margin-left: auto;
            background: linear-gradient(180deg, rgba(142, 169, 255, 0.12), rgba(255, 255, 255, 0.04));
          }}

          .bubble.assistant {{
            background: linear-gradient(180deg, rgba(94, 226, 213, 0.08), rgba(255, 255, 255, 0.04));
          }}

          .bubble-role {{
            margin-bottom: 8px;
            color: var(--muted);
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.12em;
          }}

          .bubble-text {{
            line-height: 1.75;
            font-size: 15px;
          }}

          .composer {{
            margin-top: 18px;
            padding: 16px;
            border-radius: 22px;
            border: 1px solid var(--line);
            background: rgba(255, 255, 255, 0.03);
          }}

          .composer-field {{
            min-height: 72px;
            border-radius: 18px;
            border: 1px solid var(--line);
            background: rgba(255, 255, 255, 0.04);
            color: var(--muted);
            padding: 18px;
            display: flex;
            align-items: center;
            line-height: 1.6;
          }}

          .composer-actions {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 12px;
          }}

          .composer-chip {{
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 8px 12px;
            border: 1px solid var(--line);
            background: var(--soft);
            font-size: 12px;
          }}

          .status-band {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            padding: 16px 18px;
            border-radius: 22px;
            border: 1px solid var(--line);
            background: var(--panel);
            box-shadow: var(--shadow);
          }}

          .status-label {{
            color: var(--muted);
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            margin-bottom: 6px;
          }}

          .status-value {{
            font-size: 14px;
            line-height: 1.6;
          }}

          .list-row {{
            display: grid;
            grid-template-columns: minmax(0, 0.8fr) minmax(0, 1.2fr);
            gap: 12px;
            align-items: start;
            padding: 14px 0;
            border-top: 1px solid var(--line);
          }}

          .list-row:first-child {{
            border-top: 0;
            padding-top: 0;
          }}

          .row-title {{
            font-weight: 750;
            margin-bottom: 4px;
          }}

          .row-subtitle, .row-meta {{
            color: var(--muted);
            font-size: 13px;
            line-height: 1.55;
          }}

          .path-main {{
            padding: 22px;
          }}

          .path-side {{
            padding: 22px;
            display: grid;
            align-content: start;
            gap: 12px;
          }}

          .node-box {{
            padding: 18px;
            border-radius: 18px;
            background: linear-gradient(180deg, var(--panel-strong), var(--panel));
            border: 1px solid var(--line);
            display: grid;
            gap: 8px;
          }}

          .timeline-card {{
            border-radius: 18px;
          }}

          .grid-2 {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px;
          }}

          .variant-shell.variant-b .variant-grid-b {{
            display: grid;
            grid-template-columns: minmax(0, 1.65fr) minmax(280px, 0.7fr);
            gap: 14px;
          }}

          .variant-shell.variant-b .b-hero > * {{
            margin-bottom: 0;
          }}

          .variant-shell.variant-b .b-hero .panel {{
            margin-bottom: 0;
          }}

          .variant-shell.variant-b .b-hero {{
            display: grid;
            gap: 14px;
          }}

          .variant-shell.variant-b .deck-note.dramatic {{
            border-color: color-mix(in srgb, var(--accent-2) 40%, var(--line));
          }}

          .variant-shell.variant-c .variant-grid-c {{
            display: grid;
            grid-template-columns: 220px minmax(0, 1.4fr) minmax(260px, 0.7fr);
            gap: 14px;
            align-items: start;
          }}

          .rail {{
            display: grid;
            gap: 10px;
            padding: 18px;
            position: sticky;
            top: 14px;
          }}

          .rail a {{
            display: block;
            padding: 12px 14px;
            border-radius: 14px;
            border: 1px solid var(--line);
            background: var(--panel);
          }}

          .rail-title {{
            font-size: 12px;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.14em;
            margin-bottom: 4px;
          }}

          .deck-note {{
            display: flex;
            justify-content: space-between;
            gap: 14px;
            align-items: center;
            padding: 18px 20px;
            margin-bottom: 14px;
          }}

          .variant-shell.variant-c .c-main > * + * {{
            margin-top: 14px;
          }}

          .variant-shell.variant-a .page {{
            max-width: 1600px;
          }}

          .variant-shell.variant-a .panel,
          .variant-shell.variant-a .badge,
          .variant-shell.variant-a .drawer,
          .variant-shell.variant-a .conversation-panel,
          .variant-shell.variant-a .status-band {{
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
          }}

          .floating-switcher {{
            position: fixed;
            left: 50%;
            bottom: 16px;
            transform: translateX(-50%);
            display: inline-flex;
            gap: 10px;
            align-items: center;
            padding: 10px 12px;
            border-radius: 999px;
            border: 1px solid var(--line);
            background: color-mix(in srgb, var(--panel-strong) 90%, #000 10%);
            box-shadow: var(--shadow);
            z-index: 999;
          }}

          .floating-switcher a, .floating-switcher span {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 36px;
            min-height: 36px;
            border-radius: 999px;
            border: 1px solid var(--line);
            padding: 0 12px;
            background: var(--panel);
          }}

          .floating-switcher .current {{
            min-width: 180px;
            font-weight: 700;
          }}

          @media (max-width: 1200px) {{
            .topbar, .hero-card, .variant-grid-a, .view-grid, .path-hero, .settings-layout, .variant-shell.variant-b .variant-grid-b, .variant-shell.variant-c .variant-grid-c, .workspace-frame, .simple-shell {{
              grid-template-columns: 1fr;
            }}

            .simple-sidebar {{
              border-right: 0;
              border-bottom: 1px solid var(--line);
            }}

            .simple-nav {{
              grid-template-columns: repeat(5, minmax(0, 1fr));
            }}

            .tabs {{
              grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
          }}

          @media (max-width: 820px) {{
            .page {{
              padding: 16px 12px 96px;
            }}

            .grid-3, .grid-2, .status-band, .path-node, .simple-row, .summary-grid {{
              grid-template-columns: 1fr;
            }}

            .simple-page {{
              padding: 18px;
            }}

            .simple-page-head, .setting-line, .simple-composer {{
              grid-template-columns: 1fr;
              flex-direction: column;
            }}

            .simple-nav {{
              grid-template-columns: 1fr;
            }}

            .split-note, .deck-note {{
              flex-direction: column;
              align-items: flex-start;
            }}

            .tabs {{
              grid-template-columns: 1fr;
            }}

            .workspace-header, .conversation-top {{
              flex-direction: column;
            }}

            .bubble {{
              max-width: 100%;
            }}

            .floating-switcher .current {{
              min-width: 120px;
            }}
          }}
        </style>
      </head>
      <body class="variant-{escape(variant.lower())}">
        <div class="page">
          {body}
        </div>
        {switcher}
      </body>
    </html>
    """


def application(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    if path not in ("/", ""):
        start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
        return [b"Not Found"]

    query = parse_qs(environ.get("QUERY_STRING", ""))
    state = build_mock_runtime_state()
    html = render_layout(state, query)
    payload = html.encode("utf-8")
    start_response("200 OK", [("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(payload)))])
    return [payload]


def serve(host: str = "127.0.0.1", port: int = 4173) -> None:
    last_error: OSError | None = None
    for candidate in range(port, port + 20):
        try:
            with make_server(host, candidate, application) as server:
                print(f"Learning Agent IA prototype listening on http://{host}:{candidate}")
                server.serve_forever()
                return
        except OSError as exc:
            last_error = exc
            if getattr(exc, "errno", None) != 48:
                raise

    raise last_error or OSError("no available port found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4173)
    args = parser.parse_args()
    serve(host=args.host, port=args.port)

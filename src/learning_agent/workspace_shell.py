from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from html import escape
from typing import Callable, Iterable
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import make_server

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


def _build_default_home_snapshot() -> WorkspaceHomeSnapshot:
    runtime_state = build_mock_runtime_state()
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


@dataclass(frozen=True)
class WorkspaceShellSnapshot:
    default_view: str = "home"
    default_lang: str = "zh"
    available_views: tuple[str, ...] = _VIEW_ORDER
    available_languages: tuple[str, ...] = _LANG_ORDER
    read_only: bool = True
    home: WorkspaceHomeSnapshot = field(default_factory=_build_default_home_snapshot)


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
        zh_description="这里只保留资料库壳层，不展开材料列表、来源状态或贡献记录。",
        en_description="Only the library shell is present here; material lists and provenance details are deferred.",
    ),
    "path": WorkspaceViewCopy(
        zh_title="学习路径",
        en_title="Learning Path",
        zh_kicker="独立视图 / Independent view",
        en_kicker="Independent view / 独立视图",
        zh_description="这里只保留路径壳层，不展开阶段节点、检查点或补救内容。",
        en_description="Only the path shell is present here; stage nodes and checkpoint details come later.",
    ),
    "history": WorkspaceViewCopy(
        zh_title="历史",
        en_title="History",
        zh_kicker="辅助视图 / Auxiliary view",
        en_kicker="Auxiliary view / 辅助视图",
        zh_description="这里只保留历史壳层，不展开版本差异、事件时间线或审计面板。",
        en_description="Only the history shell is present here; version diffs, event timelines, and audit panels are deferred.",
    ),
    "settings": WorkspaceViewCopy(
        zh_title="设置",
        en_title="Settings",
        zh_kicker="辅助视图 / Auxiliary view",
        en_kicker="Auxiliary view / 辅助视图",
        zh_description="这里只保留设置壳层，不展开语言、导入导出或保留策略细节。",
        en_description="Only the settings shell is present here; language, import/export, and retention details are deferred.",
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
              <div class="composer" aria-label="{escape('Compose a follow-up question' if lang == 'en' else '继续对话输入')}" data-section="composer">
                <div class="composer-placeholder">{escape(home.composer_en if lang == 'en' else home.composer_zh)}</div>
                <div class="composer-actions">
                  <span class="composer-chip">{escape('Continue conversation' if lang == 'en' else '继续对话')}</span>
                  <span class="composer-chip">{escape('Review path' if lang == 'en' else '查看路径')}</span>
                  <span class="composer-chip">{escape('Open materials' if lang == 'en' else '打开资料')}</span>
                </div>
              </div>
            </section>

            <aside class="summary-rail" aria-label="{escape('Learning state summaries' if lang == 'en' else '学习状态摘要')}">
              {_render_summary_card(home.baseline, lang)}
              {_render_summary_card(home.next_checkpoint, lang)}
              {_render_summary_card(home.learning_memory, lang)}
            </aside>
          </div>
        """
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
        border-radius: 20px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        background: rgba(255, 255, 255, 0.04);
      }}

      .composer-placeholder {{
        color: rgba(239, 246, 251, 0.72);
        line-height: 1.6;
      }}

      .composer-actions {{
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
      }}

      .composer-chip {{
        display: inline-flex;
        align-items: center;
        padding: 7px 10px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.08);
        color: rgba(239, 246, 251, 0.8);
        font-size: 12px;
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

        .home-layout {{
          grid-template-columns: 1fr;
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
      }}
    </style>
  </head>
  <body data-lang="{escape(active_lang)}" data-view="{escape(active_view)}">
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
  </body>
</html>
"""


def build_workspace_shell_app(snapshot_provider: Callable[[], WorkspaceShellSnapshot] | None = None):
    def application(environ, start_response):
        path = environ.get("PATH_INFO", "/")
        if path not in ("", "/"):
            start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
            return [b"Not Found"]

        query = parse_qs(environ.get("QUERY_STRING", ""))
        snapshot = snapshot_provider() if snapshot_provider is not None else WorkspaceShellSnapshot()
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

# Handoff: Learning Agent UI Variant A

## Context

This handoff preserves the accepted UI information architecture from the second-round throwaway prototype.

Relevant source documents:

- `PRD.md`
- `CODEBASE_DESIGN.md`
- `handoff_ui_layout.md` from `/tmp`
- `ui_structure_prototype.py`

The prototype was used only to validate UI structure. It should not be promoted directly into production code.

## Accepted product shape

Variant A is accepted as the current UI direction.

The product should be a simple learning workspace, not a dashboard of every runtime detail.

The default homepage is the learning workspace.

The primary visual area is the learning conversation.

The left sidebar is the main navigation surface:

- Learning Workspace / 学习工作台
- Materials Library / 资料库
- Learning Path / 学习路径
- History / 历史
- Settings / 设置

The right content area changes when the user selects an item in the sidebar.

## Accepted homepage structure

The workspace homepage should show:

- conversation window as the main surface
- current target
- current stage
- import and export entry points
- compact baseline summary
- compact next checkpoint summary
- compact learning memory summary

The homepage should not show:

- deep provenance graph
- complex audit detail
- login
- multi-user features
- complex import/export flow
- full runtime event log
- implementation-level module detail

## Accepted Materials view

The Materials view is an independent page.

It should show:

- source material list
- source type: PDF, image, scan, URL
- ingest status
- origin URI
- authorization scope / retention permission
- Raw -> Draft -> Canonical processing state
- compact provenance summary
- contribution records

It should not become a generic file manager.

## Accepted Learning Path view

The Learning Path view is an independent page.

It should show:

- five-stage path: Foundation, Core, Application, Reinforcement, Review
- current stage
- path nodes
- continue conversation action from a node
- curriculum lifecycle state
- checkpoint summary
- review and remediation summary

Path nodes should lead back into the conversation flow.

## Accepted History view

The History view is an auxiliary page.

It should show:

- target revisions
- curriculum versions
- runtime event summary
- evaluation / release-gate summary

It should keep detailed event logs, trace replay, and audit detail secondary.

## Accepted Settings view

The Settings view is an auxiliary page.

It should show:

- Chinese / English language switch
- import / export management entry
- learning memory management entry
- data lifecycle / retention summary
- runtime policy summary

It should not introduce first-version login or multi-user account semantics.

## PRD and Codebase Design alignment

The accepted Variant A exposes user-facing access to:

- Target clarification and current target
- Baseline as a diagnostic profile
- Source intake and supported source types
- Local knowledge processing from Raw to Draft to Canonical
- Curriculum and stage path
- Checkpoint, review, and remediation
- Target revision and curriculum version history
- Memory governance
- Contribution records and provenance summary
- Runtime events and evaluation summary
- Language switching
- Import/export entry points

The accepted Variant A deliberately keeps these behind secondary views or summaries:

- deep provenance graph
- detailed audit report
- full trace replay
- runtime policy internals
- data lifecycle matrix details

## Current prototype URL

The latest validated prototype was run with:

```bash
python3 .scratch/learning-agent-system/ui_structure_prototype.py --port 4303
```

Primary view:

```text
http://127.0.0.1:4303/?view=home&variant=A
```

Secondary views:

```text
http://127.0.0.1:4303/?view=materials&variant=A
http://127.0.0.1:4303/?view=path&variant=A
http://127.0.0.1:4303/?view=history&variant=A
http://127.0.0.1:4303/?view=settings&variant=A
```

## Implementation guidance

Do not copy the throwaway prototype directly.

Use it as a behavioral and information-architecture reference.

Implementation should preserve the existing runtime shell boundary:

- UI reads runtime state snapshots.
- UI does not perform target clarification logic.
- UI does not perform curriculum business logic.
- UI does not decide canonical truth.
- UI does not mutate memory or provenance without going through the owning modules.

## Recommended issue sequence

1. Implement learning workspace app shell.
2. Implement workspace conversation home.
3. Implement materials library view.
4. Implement learning path view.
5. Implement history and settings views.
6. Review UI against PRD and Codebase Design boundaries.

## Short verdict

Variant A is accepted as the UI structure to implement.

The product should feel like a calm learning workspace: conversation-first, sidebar-navigated, with technical state exposed only where it helps the learner understand progress and trust.

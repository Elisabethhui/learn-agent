# Handoff: Learning Agent UI Next

## 1. Purpose

This file is the next-window handoff for the Learning Agent UI work.

It records:

- what the current UI design has already completed
- what the current UI implementation boundary is
- what the current interface can actually do
- what is only visible as a read-only placeholder
- what depends on PRD / CodeBase Design contracts
- what is missing for Obsidian knowledge-base integration and Agent deployment
- what Agent Runtime Controller design decisions are now frozen for implementation
- which issues 18-30 form the runtime MVP path
- what remains after the MVP and where future iteration should focus

Use this file when opening a new Codex window to continue from the current UI branch.

## 2. Current Branch And Commit

Current UI branch:

```text
codex/learning-workspace-ui
```

Latest pushed commit:

```text
e685f4e Document learning workspace UI plan
```

Remote branch:

```text
origin/codex/learning-workspace-ui
```

GitHub PR creation URL:

```text
https://github.com/Elisabethhui/learn-agent/pull/new/codex/learning-workspace-ui
```

Unrelated local untracked files may exist in the worktree. Leave them untouched unless the user explicitly asks otherwise.

## 3. Key Files

Primary implementation:

- `src/learning_agent/workspace_shell.py`
- `tests/test_workspace_shell.py`

Current UI planning artifacts:

- `.scratch/learning-agent-system/handoff-ui-variant-a.md`
- `.scratch/learning-agent-system/ui_structure_prototype.py`
- `.scratch/learning-agent-system/issues/12-learning-workspace-app-shell.md`
- `.scratch/learning-agent-system/issues/13-workspace-conversation-home.md`
- `.scratch/learning-agent-system/issues/14-materials-library-view.md`
- `.scratch/learning-agent-system/issues/15-learning-path-view.md`
- `.scratch/learning-agent-system/issues/16-history-and-settings-views.md`
- `.scratch/learning-agent-system/issues/17-ui-boundary-review.md`
- `.scratch/learning-agent-system/issues/18-runtime-controller-vertical-slice.md`
- `.scratch/learning-agent-system/issues/19-message-event-persistence-boundary.md`
- `.scratch/learning-agent-system/issues/20-model-provider-and-fake-provider-seam.md`
- `.scratch/learning-agent-system/issues/21-prompt-runner-seam-and-typed-results.md`
- `.scratch/learning-agent-system/issues/22-post-message-endpoint-contract.md`
- `.scratch/learning-agent-system/issues/23-workspace-read-endpoint-and-projection.md`
- `.scratch/learning-agent-system/issues/24-composer-submit-contract.md`
- `.scratch/learning-agent-system/issues/25-conversation-phase-and-target-clarification-routing.md`
- `.scratch/learning-agent-system/issues/26-degraded-mode-and-error-events.md`
- `.scratch/learning-agent-system/issues/27-runtime-vault-backed-persistence.md`
- `.scratch/learning-agent-system/issues/28-real-model-provider-adapter.md`
- `.scratch/learning-agent-system/issues/29-lightweight-baseline-and-learning-turns.md`
- `.scratch/learning-agent-system/issues/30-runtime-boundary-review-and-next-scope.md`

Product / architecture source of truth:

- `.scratch/learning-agent-system/PRD.md`
- `.scratch/learning-agent-system/CODEBASE_DESIGN.md`
- `docs/adr/0001-conversation-first-runtime-controller.md`
- `.scratch/learning-agent-system/TODO.md`

Related backend/domain contracts:

- `src/learning_agent/storage_contract.py`
- `src/learning_agent/provenance.py`
- `src/learning_agent/runtime_shell.py`
- `src/learning_agent/curriculum.py`
- `src/learning_agent/memory_governance.py`
- `src/learning_agent/evaluation.py`

## 4. Current UI Design Status

Variant A is accepted as the current UI direction.

The product shape is:

- learning workspace is the default homepage
- conversation is the primary visual surface
- left sidebar is the main navigation surface
- materials library is an independent view
- learning path is an independent view
- history and settings are auxiliary views
- technical state appears as summaries, not as the main visual

The navigation views are:

- `home` - Learning Workspace / 学习工作台
- `materials` - Materials Library / 资料库
- `path` - Learning Path / 学习路径
- `history` - History / 历史
- `settings` - Settings / 设置

The UI supports:

- Chinese-first labels
- English switch through `lang=en`
- page switching through `view=...`
- read-only rendering of the current learning-agent state model

## 5. Current Development Boundary

The current UI is a read-only workspace shell.

It is not yet the full learning agent product.

The UI may:

- render state snapshots
- switch views
- switch language
- show user-facing summaries
- expose navigation entry points
- link a learning-path node back to the conversation surface

The UI must not yet:

- perform target clarification logic
- call an LLM provider
- mutate curriculum state directly
- decide canonical knowledge truth
- write to memory directly
- write to provenance directly
- perform real import/export
- perform real upload or extraction
- perform login or multi-user account behavior
- show a deep provenance graph as a main visual
- expose full audit or trace replay as the primary UI

In code, this is represented by `WorkspaceShellSnapshot(read_only=True)` and disabled import/export entry links.

## 6. How To View Locally

Fixed local shell port:

```text
http://127.0.0.1:4170/?view=home&lang=zh
http://127.0.0.1:4170/?view=materials&lang=zh
http://127.0.0.1:4170/?view=path&lang=zh
http://127.0.0.1:4170/?view=history&lang=zh
http://127.0.0.1:4170/?view=settings&lang=zh
```

Switch to English with:

```text
lang=en
```

Port policy:

- The learning workspace shell uses `4170` as the fixed local display port.
- Do not introduce a new display port just because `4170` is already occupied; stop the stale `4170` process and restart the same port instead.
- Keep any new local runtime or UI entrypoints pinned to `4170` unless a new documented decision changes the fixed port.

The older throwaway prototype can be run separately:

```bash
python3 .scratch/learning-agent-system/ui_structure_prototype.py --port 4303
```

Prototype URL:

```text
http://127.0.0.1:4303/?view=home&variant=A
```

The throwaway prototype is only an information-architecture reference. Do not promote it directly into production code.

## 7. What The Current Interface Can Actually Do

This table describes what can be observed or operated through the current UI, not everything that exists in the PRD or backend modules.

| Page | What the user can see / operate through the interface | Actually works now | Not yet supported |
|---|---|---|---|
| Learning Workspace / Home | Default homepage, left navigation, Chinese/English switch, conversation primary surface, current target, current stage, baseline summary, next checkpoint summary, learning memory summary | Page rendering works; view switching works; language switching works; static conversation display works | No real message input; no LLM call; no target clarification mutation; no generated next learning step |
| Materials Library | Source material list, source type, ingest status, origin URI, authorization scope, Raw -> Draft -> Canonical processing state, contribution records, compact provenance summary | Independent read-only materials page renders correctly | No upload; no PDF/image/scan/URL ingestion from UI; no text extraction; no real write into local knowledge base |
| Learning Path | Five-stage path, current stage, checkpoint state, review state, remediation state, curriculum lifecycle state, node action back to conversation | Independent read-only learning path renders correctly; node links point back to home conversation area | No dynamic path progression; no node-level conversation continuation backed by agent runtime; no checkpoint result mutation |
| History | Target revisions, curriculum version history, runtime event summary, evaluation/release-gate summary; detail sections collapsed by default | Auxiliary history view renders correctly; collapsed details boundary is preserved | No restore, rollback, replay, or audit drill-down action |
| Settings | Language switch, import/export entry points, learning-memory management entry, data lifecycle/retention summary, runtime policy/token-budget summary | Language switching works; settings information renders as read-only summaries | No persisted settings; no real import/export; no memory delete/isolate UI; no deployment configuration UI |
| Local shell | `view=...` and `lang=...` query params | WSGI shell renders the selected view and language | Not production deployment; no auth; no API-backed mutation |

## 8. Current Verified Review Result

Issue 17 boundary review found no blocking UI boundary violations.

Confirmed:

- home, materials, path, history, and settings render in Chinese and English
- history detail blocks are collapsed by default
- history and settings remain auxiliary views
- materials remains an independent view
- learning path remains an independent view
- conversation remains the home primary visual surface
- import/export entries are present but not implemented as complex flows
- no login, multi-user, deep provenance graph, or complex audit detail was introduced into the main UI

Tests previously run:

```bash
python3 -m unittest tests.test_workspace_shell tests.test_runtime_shell tests.test_runtime_policy tests.test_evaluation_traceability tests.test_curriculum_orchestration tests.test_memory_governance tests.test_source_provenance tests.test_retention_matrix tests.test_target_intake tests.test_storage_contract tests.test_target_revision tests.test_workspace_shell
python3 -m compileall -q src tests
```

Also verified:

- render smoke check against the live shell on `http://127.0.0.1:4174/`
- rendered HTML for home, materials, path, history, and settings in both `zh` and `en`
- history contains two `<details>` blocks and neither is open by default

## 9. PRD / CodeBase Design Alignment

The current UI intentionally exposes these PRD concepts only as user-facing surfaces or summaries:

- target clarification and current target
- baseline diagnostic profile
- source intake and supported source types
- local knowledge processing from Raw to Draft to Canonical
- curriculum and stage path
- checkpoint, review, and remediation
- target revision and curriculum version history
- memory governance
- contribution records and provenance summary
- runtime events and evaluation summary
- Chinese/English switching
- import/export entry points

The current UI deliberately keeps these secondary:

- deep provenance graph
- detailed audit report
- full trace replay
- runtime policy internals
- full data lifecycle matrix details
- deployment internals
- backend implementation details

## 10. Obsidian Knowledge Base Status

Obsidian-style local knowledge base is planned, but not fully implemented.

Important clarification:

- Issue 18 does not require the Obsidian desktop app to be installed.
- Issue 18 should build an Obsidian-compatible vault, meaning a normal local folder with Markdown files, YAML frontmatter, JSONL event logs, and optional derived indexes.
- Obsidian is only an optional human viewer/editor for that folder.
- The source of truth is the vault file contract, not the Obsidian application.

PRD status:

- Planned.
- The PRD requires a local reusable knowledge base / LLM wiki / Obsidian-style store.
- The PRD includes Raw Zone, Draft Zone, Canonical Zone, source contribution history, memory, retention, export, and migration.

CodeBase Design status:

- Planned in detail.
- The design defines Markdown + YAML frontmatter as durable human-readable storage.
- The design defines JSONL runtime logs and SQLite indexes.
- The design defines an Obsidian-style vault structure.
- The design states that the Obsidian vault is an external seam and filesystem/Markdown parsing are adapter responsibilities.

Current code status:

- Partially implemented at contract/model level.
- `storage_contract.py` defines vault zones, naming conventions, access policies, raw payload paths, markdown paths, JSONL paths, and SQLite index paths.
- `provenance.py` defines `SourceIntake`, `SourceMaterial`, `ContributionRecord`, and `ContributionGraph` behavior.
- These are not yet wired into a real Obsidian vault adapter.

Current UI status:

- Materials page can show source and provenance summaries.
- Settings page can show lifecycle/import/export/memory summaries.
- The UI does not yet read from or write to a real Obsidian vault.

Bottom line:

Obsidian is not missing from the product plan. It is planned and partially modeled, but the real persistence adapter and file materialization work still need to be implemented.

## 11. Agent Runtime / Deployment Status

Agent runtime:

- The system has runtime shell and adapter-boundary concepts.
- `runtime_shell.py` defines `LearningAgentAdapter`, `load_runtime_state()`, and `append_event(event)`.
- There is an `InMemoryLearningAgentAdapter`.
- The current UI reads rendered snapshots; it does not yet run an LLM-backed learning conversation loop.
- `target_intake.py` contains rule-based target clarification behavior.
- `target_flow.py` can build a target-flow snapshot from a request.
- The current system does not yet have a formal conversation controller that accepts a user message, chooses the current learning step, calls the right domain module or model provider, appends events, persists state, and returns an assistant reply.
- The current system does not yet have a model/provider settings surface for choosing local/remote model behavior or configuring provider credentials.

Deployment:

- No production deployment implementation is complete.
- Current local serving is a WSGI shell suitable for local validation.
- There is no full production server packaging, deployment config, Docker/systemd/cloud target, health check, or deployment guide yet.

Bottom line:

Agent deployment is not finished. It should be planned as a later implementation slice after real persistence, real conversation orchestration, and model/provider configuration are in place.

Current gap:

The PRD clearly plans a real learning agent, and the codebase has domain modules for target clarification, curriculum, provenance, memory, and evaluation. However, there is not yet a complete Agent Loop implementation.

The missing Agent Loop should define:

- user message input
- conversation state loading
- step routing: target clarification, baseline, source intake, curriculum, checkpoint, review, revision, or memory
- domain module invocation
- optional LLM/model-provider invocation
- assistant reply generation
- runtime event append
- vault-backed state persistence
- UI refresh from the updated snapshot

## 12. Key Dependency Map

| UI area | Depends on | Current dependency status |
|---|---|---|
| Home conversation | Target clarifier, baseline vector, curriculum snapshot, memory summary, agent runtime | Domain modules exist; UI currently renders static/read-only snapshot; no live agent loop |
| Materials library | Source intake, storage contract, provenance/contribution graph, source plugin host | Contract/model exists; real upload/extraction/vault write missing |
| Learning path | Curriculum orchestrator, checkpoint, review, remediation, target revision | Core orchestration exists; UI renders read-only path; no UI mutation |
| History | Target revision, curriculum version history, runtime events, evaluation harness | Domain objects exist; UI renders summaries; no replay/rollback action |
| Settings | Language mode, retention matrix, memory governance, runtime policy, model/provider settings, import/export | Summaries render; language switch works; settings persistence, provider configuration, and import/export are missing |
| Obsidian vault | Storage contract, filesystem adapter, Markdown parser/writer, JSONL event writer, SQLite indexer | Storage contract exists; adapter/indexer/materializer missing |
| Deployment | Server entrypoint, config/env, health check, packaging, docs | Not implemented beyond local shell |

## 12.1 Updated Issue Layering

The Agent Runtime Controller design pass is now complete.

The source of truth is:

- `PRD.md` section `10A`
- `CODEBASE_DESIGN.md` section `11A`
- `docs/adr/0001-conversation-first-runtime-controller.md`
- issues `18` through `30`

The previous idea that issue 18 should start with an Obsidian vault adapter has been superseded. The next implementation must first make the conversation turn real.

| Layer | Issues | Meaning | UI effect |
|---|---|---|---|
| Runtime MVP core | 18-24 | Message command, controller, stores, fake provider, prompt runner, `POST /message`, `GET /workspace`, Composer submit | Home conversation becomes interactive and can show agent replies plus updated summaries |
| Runtime behavior hardening | 25-26 | Conversation phase, target clarification routing, degraded/error behavior | The agent behaves predictably across target clarification and provider failures |
| Runtime persistence/provider expansion | 27-28 | Vault-backed runtime persistence and first real model provider adapter | State can survive restart; real LLM mode can be added without removing fake/no-key mode |
| Product continuity | 29 | Lightweight baseline and learning turns | The agent can continue after target convergence without full source/curriculum implementation |
| Boundary review | 30 | Review runtime implementation against PRD, CodeBase Design, and ADR | Confirms the MVP did not leak logic into UI/provider/storage |

## 13. Current Runtime MVP Decisions

These decisions are frozen for issues 18-30 unless a new ADR changes them.

- The Composer submits natural language text to `POST /message`; it does not submit workflow `action_type`.
- The server records `detected_intent` for debugging and replay.
- `POST /message` synchronously completes one short turn, not long-running source ingestion or full planning work.
- A `Conversation` is a durable dialogue thread; a process/browser session is shorter-lived and separate.
- `ConversationMessage` is the UI transcript record; `RuntimeEvent` is the audit/replay record.
- Runtime events may reference messages, but the UI must not reconstruct chat bubbles from event logs.
- The Agent Runtime Controller orchestrates one turn but does not own vault/file details, provider internals, or HTML rendering.
- Prompt Runner owns prompt jobs and typed prompt results.
- Model Provider owns low-level generation, fake/no-key mode, and provider error normalization.
- Fake/no-key mode is first-class and must use the same provider seam as real model mode.
- The UI sees progress through assistant messages, workspace projection updates, provider/degraded status, and History event summaries.

## 13.1 Original Grill Objective Audit

The current planning state matches the original `grill-with-docs` objective.

| Original missing area | Current planning coverage | Follow-up note |
|---|---|---|
| Agent Runtime Controller | PRD `10A`, CodeBase Design `11A`, ADR 0001, issue 18 | Ready for implementation |
| Chat input handling | PRD `10A.1`, issue 22, issue 24 | UI sends natural-language text, not action enum |
| LLM / Model Provider seam | PRD `10A.5`, CodeBase Design `11A.7-11A.8`, issue 20, issue 28 | Fake/no-key first; real provider later |
| Prompt Runner seam | CodeBase Design `11A.7`, issue 21 | Prompt jobs and typed results are separate from provider |
| `POST /message` endpoint | PRD `10A.3`, CodeBase Design `11A.3`, issue 22 | One short synchronous turn |
| Composer submit contract | PRD `10A.1`, issue 24 | Idempotent submit with `client_message_id` |
| Message/session/conversation state model | PRD `10A.4`, CodeBase Design `11A.4`, issue 19, issue 30 | Session and conversation are now explicitly distinct |
| Event append and persistence boundary | PRD `10A.2`, CodeBase Design `11A.2`, issue 19, issue 27 | In-memory first, vault-backed later |
| No-key / fake provider fallback | PRD `10A.5`, CodeBase Design `11A.8`, issue 20, issue 26 | Must use same seam as real provider |
| UI sees agent reply and updated state | PRD `10A.6`, CodeBase Design `11A.9`, issue 23, issue 24 | `POST /message` and `GET /workspace` return projection/messages |
| PRD addendum | `PRD.md` section `10A` | Done |
| CodeBase Design addendum | `CODEBASE_DESIGN.md` section `11A` | Done |
| New issues 18-30 | `.scratch/learning-agent-system/issues/18-*.md` through `30-*.md` | Done |
| Acceptance criteria | Each issue file has checklist criteria | Done |
| Must-do vs postposed work | Issue priority fields, handoff sections 12.1/14/15, `TODO.md` | Done |

No additional blocking grill questions remain for the runtime MVP. Future grilling should be phase-specific, such as source ingestion or full curriculum planning, after issue 30 or when a later phase starts.

## 14. What The MVP Does Not Include

Issues 18-30 are intentionally an MVP for the conversation runtime. They do not finish the whole Learning Agent.

Not included in the runtime MVP:

- source upload UI
- PDF/image/scan/URL extraction from Composer
- source plugin host implementation
- draft knowledge materialization from real documents
- canonical promotion workflow
- full baseline assessment and scoring
- full curriculum generation from source material
- checkpoint scoring and remediation execution
- long-term memory promotion and correction UI
- import/export operations
- rollback, replay, restore, and deep audit actions
- streaming token output
- async job runner
- production deployment package
- login, multi-user accounts, or auth

These are not forgotten. They belong to the post-MVP roadmap in `TODO.md`.

## 15. Post-MVP Iteration Path

After issue 30 passes, use the result as a working conversation runtime and iterate in product layers.

Recommended order:

| Phase | Focus | Why it comes next |
|---|---|---|
| A | Real runtime persistence and restart recovery | Makes the working conversation durable enough for serious use |
| B | Source ingestion and vault materialization | Turns Materials from read-only/demo into real learning inputs |
| C | Draft/canonical knowledge promotion | Gives the agent reusable local knowledge instead of one-off chat context |
| D | Full baseline and curriculum planning | Lets the agent produce grounded stage plans from target, sources, and memory |
| E | Checkpoint, review, and remediation execution | Turns the plan into a learning loop rather than a static path |
| F | Memory governance UI and operations | Lets users inspect, correct, delete, isolate, and trust retained memory |
| G | Import/export, migration, and deployment | Makes the system portable and operable outside local dev |
| H | Evaluation, replay, and release hardening | Uses the event history to measure quality and prevent regressions |

When a future phase feels ambiguous, use `grill-with-docs` again for that phase only, then create a new issue sequence. Do not reopen the entire PRD unless the product direction changes.

## 16. Next Implementation Window

The next new Codex window should implement issue 18, not continue design work.

Suggested prompt:

```text
[$implement](/Users/huguoqing/.codex/skills/implement/SKILL.md)

请先读取：

- .scratch/learning-agent-system/handoff_ui_next.md
- .scratch/learning-agent-system/PRD.md
- .scratch/learning-agent-system/CODEBASE_DESIGN.md
- docs/adr/0001-conversation-first-runtime-controller.md
- .scratch/learning-agent-system/issues/18-runtime-controller-vertical-slice.md
- src/learning_agent/runtime_shell.py
- src/learning_agent/workspace_shell.py
- src/learning_agent/target_intake.py
- src/learning_agent/target_flow.py
- src/learning_agent/runtime_policy.py

当前目标：
实现 issue 18 Runtime Controller Vertical Slice。

约束：
- 按 issue 18 验收标准实现
- 使用 TDD，小步提交行为
- 不实现 source ingestion、canonical promotion、完整 baseline、checkpoint scoring、memory promotion、streaming、async job runner
- 不让 UI 拥有 target clarification / prompt / provider / persistence 逻辑
- fake/no-key path 必须可跑
- 不碰无关文件和用户未提交改动
```

Expected implementation proof for issue 18:

- a message command can become one assistant reply
- events are appended through a boundary
- fake/no-key mode works
- workspace projection is returned
- invalid empty text is rejected

## 17. Suggested Skills

Recommended skills for next work:

- `implement` - use for issue 18 and later implementation issues
- `tdd` - use inside each implementation issue
- `code-review` - use after each implementation slice
- `grill-with-docs` - use later when starting a new post-MVP phase, not before issue 18
- `domain-modeling` - use if future terms such as conversation, session, turn, runtime event, memory, or provenance become overloaded
- `codebase-design` - use when adding a new seam or changing module responsibility

Do not use `prototype` for issue 18. The next blocker is implementation, not UI exploration.

## 18. Short Verdict

The current UI structure is reasonable and accepted.

The runtime MVP plan is now ready to implement.

Keep:

- conversation-first learning workspace
- left sidebar navigation
- independent Materials view
- independent Learning Path view
- auxiliary History and Settings views
- Chinese-first / English-switchable interface
- UI as renderer of server-owned runtime state

Build next:

- issue 18 Runtime Controller Vertical Slice
- then issues 19-24 to make the Composer submit path real end to end

Postpone until after the runtime MVP:

- source upload/import
- real Obsidian vault materialization for learning content
- canonical promotion
- full baseline/curriculum/checkpoint loop
- memory mutation UI
- rollback/replay/audit drill-down
- production deployment

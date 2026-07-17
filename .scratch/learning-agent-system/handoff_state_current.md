# Learning Agent Handoff State

This is the filled handoff for the current project state.
Use it directly in a fresh Codex window.

## 1. Project overview

**Project name:** Learning Agent System

**One-line summary:** A production-oriented learning agent that clarifies a user's target, establishes a baseline, ingests and tracks source materials, builds staged curriculum and review loops, supports target revision and memory governance, and exposes audit/traceability in a read-only runtime shell.

**Project goals:**

- Help a user converge on a learning target through bounded clarification.
- Turn source materials into a tracked knowledge/provenance workflow.
- Build a staged learning loop with checkpoints, review, revision, memory, and evaluation.

**Current phase:** Post-closure stabilization / productization prep

## 2. Current conclusion

| Item | Status | Notes |
|---|---|---|
| PRD | Done | Product requirements are frozen in `.scratch/learning-agent-system/PRD.md` |
| DESIGN_DRAFT | Done | Confirmed design decisions are frozen in `.scratch/learning-agent-system/DESIGN_DRAFT.md` |
| CODEBASE_DESIGN | Done | Module boundaries, storage, state machine, and interfaces are frozen in `.scratch/learning-agent-system/CODEBASE_DESIGN.md` |
| Stage 1-6 | Done | Stage contracts and implementation slices are complete |
| Issues 1-11 | Done | Main slices are complete |
| Closure audit | Passed | No blocking gap remains |

**Overall judgment:** The architecture is closed. Do not reopen stage design unless a real blocking mismatch is found.

## 3. What has already been completed

### Main chain

- Target clarification with a bounded 5-round cap
- Baseline diagnostic vector as a separate identity
- Read-only runtime shell
- Source ingest and provenance graph
- Curriculum / checkpoint / review loop
- Target revision and curriculum versioning
- Short-term and long-term memory governance
- Evaluation and traceability harness

### Important artifacts

- `/.scratch/learning-agent-system/handoff_state.md`
- `/.scratch/learning-agent-system/handoff_state_cn.md`
- `/.scratch/learning-agent-system/handoff_state_template.md`
- `/.scratch/learning-agent-system/handoff-open-window.md`
- `/.scratch/learning-agent-system/handoff_stage_next.md`
- `/.scratch/learning-agent-system/PRD.md`
- `/.scratch/learning-agent-system/DESIGN_DRAFT.md`
- `/.scratch/learning-agent-system/CODEBASE_DESIGN.md`
- `/.scratch/learning-agent-system/stages/`
- `/.scratch/learning-agent-system/issues/`
- `src/learning_agent/`
- `tests/`

### Latest verified runtime shape

The runtime shell should show:

- current target
- baseline diagnostic vector
- source / provenance state
- curriculum / stage / checkpoint state
- review / remediation state
- target revision history
- long-term memory state
- evaluation / trace / audit state

## 4. What can still be verified

The next session should verify, not redesign.

### UI-visible checks

- Current target is visible
- Baseline is visible
- Source provenance is visible
- Curriculum and checkpoint state are visible
- Review / remediation state is visible
- Target revision history is visible
- Memory state is visible
- Evaluation / audit state is visible

### Runtime boundary checks

- Runtime shell remains read-only
- Provenance does not absorb curriculum logic
- Curriculum does not absorb memory logic
- Revision remains separate from memory governance
- Evaluation reads runtime facts, not design blueprints

### End-to-end smoke

Run this flow:

1. vague target
2. target clarification
3. baseline
4. source ingest
5. provenance
6. curriculum
7. checkpoint / review
8. target revision
9. memory update
10. evaluation trace

If this chain works and the UI can show it, the main system is operational.

## 5. Where to look

### First-read docs

1. `/.scratch/learning-agent-system/handoff_state.md`
2. `/.scratch/learning-agent-system/handoff-open-window.md`
3. `/.scratch/learning-agent-system/handoff_stage_next.md`
4. `/.scratch/learning-agent-system/PRD.md`
5. `/.scratch/learning-agent-system/DESIGN_DRAFT.md`
6. `/.scratch/learning-agent-system/CODEBASE_DESIGN.md`

### Stage contracts

- `/.scratch/learning-agent-system/stages/stage-1-runtime-shell.md`
- `/.scratch/learning-agent-system/stages/stage-2-target-baseline.md`
- `/.scratch/learning-agent-system/stages/stage-3-source-provenance.md`
- `/.scratch/learning-agent-system/stages/stage-4-curriculum-checkpoint.md`
- `/.scratch/learning-agent-system/stages/stage-5-revision-memory.md`
- `/.scratch/learning-agent-system/stages/stage-6-evaluation-traceability.md`

### Implementation code

- `src/learning_agent/runtime_shell.py`
- `src/learning_agent/target_flow.py`
- `src/learning_agent/provenance.py`
- `src/learning_agent/curriculum.py`
- `src/learning_agent/memory_governance.py`
- `src/learning_agent/evaluation.py`
- `tests/`

## 6. What to do next

### Next action

Run a final verification session focused on:

1. closure audit check
2. minimal end-to-end smoke
3. browser-level UI visibility
4. boundary checks

### If everything passes

Move to:

- stabilization
- UX polish
- regression hardening
- release preparation

### If something fails

Only fix the blocking gap.

Do not:

- redesign the frozen architecture
- expand scope
- create new broad issue sets

## 7. What must not be done

- Do not reopen Stage 1-6 architecture
- Do not treat the stage contracts as the source of truth over PRD / DESIGN_DRAFT / CODEBASE_DESIGN
- Do not treat point MD summaries as design documents
- Do not let runtime shell become a write path for business logic
- Do not create new issue slices unless a true blocking gap exists

## 8. Suggested skills for the next session

- `code-review` for closure validation
- `implement` only if a blocking gap is found
- `handoff` if the next session gets full
- `ask-matt` if the next step is unclear

## 9. Copy-paste prompt for a fresh window

```markdown
[$ask-matt](/Users/huguoqing/.agents/skills/ask-matt/SKILL.md)

请先读取以下文件：
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff_state_current.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff_state.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff-open-window.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff_stage_next.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/PRD.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/DESIGN_DRAFT.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/CODEBASE_DESIGN.md

当前项目已经完成 Stage 1 到 Stage 6 的实现和收口审计，且没有 blocking gap。

请做三件事：
1. 复核当前收口结论是否仍成立
2. 跑一个最小端到端 smoke scenario
3. 只列出会阻塞收口或稳定化的 gap

输出要求：
- 给我一个简短结论
- 给我一个验证清单
- 给我一个下一步行动建议
- 不要重开 Stage 1-6 架构
- 不要切新 issue
```


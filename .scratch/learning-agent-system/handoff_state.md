# Learning Agent Handoff State

This file is the fastest possible entrypoint for a fresh Codex window.

If a new session reads only this file, it should immediately know:

- what this project is
- where the source of truth lives
- what has already been completed
- what to do next
- what not to do

## 1. Project summary

This repository implements a production-oriented learning agent.

The agent is designed to:

- help the user clarify a learning target
- build a baseline diagnostic profile
- ingest user-uploaded or external learning materials
- maintain source provenance and contribution history
- generate a staged curriculum with checkpoints and review
- support target revision and curriculum versioning
- govern short-term and long-term memory
- evaluate and audit runtime behavior

The UI/runtime shell is intended to show the learning state evolving, not just the final answer.

## 2. Current status

### Overall status

- Main architecture: frozen
- Stage 1 through Stage 6: completed
- Final closure audit: passed
- Blocking gaps: none
- Current phase: stabilization / productization prep

### What is already done

| Area | Status | Where to look | What it means |
|---|---|---|---|
| PRD | Done | `/.scratch/learning-agent-system/PRD.md` | Product-level requirements are defined |
| DESIGN_DRAFT | Done | `/.scratch/learning-agent-system/DESIGN_DRAFT.md` | Confirmed design decisions and defaults are recorded |
| CODEBASE_DESIGN | Done | `/.scratch/learning-agent-system/CODEBASE_DESIGN.md` | Module boundaries, storage, state machine, and interfaces are defined |
| Stage contracts | Done | `/.scratch/learning-agent-system/stages/` | Acceptance anchors for Stage 1-6 exist |
| Issues 1-11 | Done | `/.scratch/learning-agent-system/issues/` | Implementation slices are split and completed |
| Runtime shell | Done | `src/learning_agent/runtime_shell.py` | Read-only UI shell exists |
| Target clarification / baseline | Done | `src/learning_agent/target_flow.py` | Clarification and baseline flow exists |
| Source ingest / provenance | Done | `src/learning_agent/provenance.py` | Source ingest and provenance graph exist |
| Curriculum / checkpoint loop | Done | `src/learning_agent/curriculum.py` | Curriculum orchestration exists |
| Target revision / memory | Done | `src/learning_agent/curriculum.py`, `src/learning_agent/memory_governance.py` | Revision and memory governance exist |
| Evaluation / traceability | Done | `src/learning_agent/evaluation.py` | Audit and replay support exist |
| Closure audit | Done | latest audit result in conversation | No blocking gap found |

### What the system can currently show

The final UI/runtime surface should expose:

- current target
- baseline diagnostic vector
- source / provenance state
- curriculum / stage / checkpoint state
- review / remediation state
- target revision history
- long-term memory state
- evaluation / trace / audit state

## 3. Where to find things

### Source of truth docs

Read these first:

1. `/.scratch/learning-agent-system/handoff-open-window.md`
2. `/.scratch/learning-agent-system/handoff_stage_next.md`
3. `/.scratch/learning-agent-system/PRD.md`
4. `/.scratch/learning-agent-system/DESIGN_DRAFT.md`
5. `/.scratch/learning-agent-system/CODEBASE_DESIGN.md`

### Stage contracts

- `/.scratch/learning-agent-system/stages/stage-1-runtime-shell.md`
- `/.scratch/learning-agent-system/stages/stage-2-target-baseline.md`
- `/.scratch/learning-agent-system/stages/stage-3-source-provenance.md`
- `/.scratch/learning-agent-system/stages/stage-4-curriculum-checkpoint.md`
- `/.scratch/learning-agent-system/stages/stage-5-revision-memory.md`
- `/.scratch/learning-agent-system/stages/stage-6-evaluation-traceability.md`

### Implementation code

- `src/learning_agent/`
- `tests/`

### Issues

- `/.scratch/learning-agent-system/issues/`

### Research artifacts

- `/.scratch/learning-agent-system/research-domain-safety-taxonomy.md`
- `/.scratch/learning-agent-system/research-long-term-memory-retention.md`
- `/.scratch/learning-agent-system/research-baseline-rubric-scoring-items.md`
- `/.scratch/learning-agent-system/research-detailed-evaluation-benchmark-design.md`

### Handoff artifacts

- `/.scratch/learning-agent-system/handoff.md`
- `/.scratch/learning-agent-system/handoff-mainPRD.md`
- `/.scratch/learning-agent-system/handoff-prototype.md`
- `/.scratch/learning-agent-system/handoff-stage.md`
- `/.scratch/learning-agent-system/handoff_stage_next.md`
- `/.scratch/learning-agent-system/handoff-open-window.md`

## 4. What to do next

The next session should **not** reopen architecture.

It should do this sequence:

1. Verify the closure state against the stage contracts.
2. Run one minimal end-to-end smoke scenario.
3. Check that the runtime shell remains read-only.
4. Check that provenance, curriculum, revision, memory, and evaluation still keep their boundaries.
5. Only report blocking gaps.
6. If there is no blocking gap, move into stabilization / productization prep.

### Minimal smoke scenario

Use this flow:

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

## 5. What should not be done anymore

Do not:

- redesign the frozen architecture
- reopen Stage 1-6 contracts unless a real mismatch is found
- create new broad issue sets without a blocking gap
- treat point MD summaries as the source of truth for the architecture
- expand scope before the main chain is verified
- make runtime shell write into business logic

## 6. Suggested next-session skills

- `code-review` to verify closure and boundaries
- `implement` only if a blocking gap is found
- `handoff` again if the next session becomes too full
- `ask-matt` if the next step is unclear

## 7. Copy-paste prompt for a fresh window

```markdown
[$ask-matt](/Users/huguoqing/.agents/skills/ask-matt/SKILL.md)

请先读取以下文件：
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

## 8. One-line interpretation

This project is already architecturally closed.
The next session should verify, stabilize, and prepare for productization, not redesign.

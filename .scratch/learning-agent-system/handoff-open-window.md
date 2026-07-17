# Learning Agent Handoff: Fresh-Window Bootstrap

## What this file is for

This file is the first thing a fresh Codex window should read.

Its job is to answer four questions immediately:

1. What is this project?
2. What has already been completed?
3. What should the next session do?
4. What must the next session avoid?

This is **not** the full project specification. It is the shortest reliable bootstrap for a new session.

## Read order

A fresh session should read these in this order:

1. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff-open-window.md`
2. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff_stage_next.md`
3. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/PRD.md`
4. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/DESIGN_DRAFT.md`
5. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/CODEBASE_DESIGN.md`
6. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/stages/stage-1-runtime-shell.md`
7. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/stages/stage-2-target-baseline.md`
8. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/stages/stage-3-source-provenance.md`
9. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/stages/stage-4-curriculum-checkpoint.md`
10. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/stages/stage-5-revision-memory.md`
11. `/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/stages/stage-6-evaluation-traceability.md`

## One-paragraph project summary

This project is a production-oriented learning agent. It:

- clarifies a user's learning target through bounded dialogue
- establishes a baseline diagnostic profile
- ingests user-provided or external source material
- maintains source provenance and contribution history
- builds a staged curriculum with checkpoints and review
- supports target revision and curriculum versioning
- governs short-term and long-term memory
- evaluates and audits the full runtime chain

The system is designed so that the UI shows the learning state evolving, not just a final answer.

## Current status

The main architecture is already frozen and the main chain is closed.

Completed and verified:

- PRD
- DESIGN_DRAFT
- CODEBASE_DESIGN
- Stage 1 through Stage 6 contracts
- Stage 1 through Stage 6 implementation slices
- source ingest / provenance
- target clarification / baseline
- curriculum / checkpoint / review
- target revision / memory governance
- evaluation / traceability
- final closure audit

Current conclusion:

- no blocking gap remains
- the system can be closed at the architecture level
- the next work is stabilization, verification, and productization prep

## What is already known and should not be re-opened casually

The following decisions are already settled:

- target clarification is capped at 5 rounds
- baseline is a separate diagnostic vector with its own identity
- source material is reference input, not absolute truth
- conflict handling favors user choice with recommendation
- curriculum is staged and checkpoint-driven
- target revision preserves history
- memory is split into short-term and long-term
- evaluation reads runtime facts, provenance, and history
- runtime shell is read-only
- provenance / curriculum / revision / memory / evaluation boundaries must stay separate

## What the next session should do

The next session should do only this:

1. Confirm the closure state against the existing docs and stage contracts.
2. Run one minimal end-to-end smoke scenario.
3. Check that the runtime shell still shows the main state surfaces.
4. Check that no module boundary has drifted.
5. Fix only blocking gaps, if any.
6. If no blocking gaps remain, move to stabilization and productization prep.

## Minimal end-to-end smoke scenario

Use this sequence:

1. vague target
2. target clarification
3. baseline
4. source ingest
5. provenance graph
6. curriculum
7. checkpoint / review
8. target revision
9. memory update
10. evaluation trace

If this chain works and remains visible in the UI, the main system is operational.

## What the next session must not do

Do not:

- reopen the frozen architecture
- redesign the stage contracts
- expand scope before verification
- create new broad issue sets unless a real blocking gap is found
- treat stage contract files as the source of truth for design
- treat point MD summaries as a substitute for the architecture docs

## Suggested skills for the next session

- `code-review` for closure verification
- `implement` only if a blocking gap must be fixed
- `ask-matt` if the next step is unclear
- `handoff` again if the session becomes too full

## Suggested next prompt for a fresh window

```markdown
[$ask-matt](/Users/huguoqing/.agents/skills/ask-matt/SKILL.md)

请先读取以下文件：
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff-open-window.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff_stage_next.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/PRD.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/DESIGN_DRAFT.md
- /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/CODEBASE_DESIGN.md

项目已经完成 Stage 1 到 Stage 6 的实现与收口审计。
现在不要重开架构，不要切新需求。

请做三件事：
1. 复核当前收口结论是否仍成立
2. 跑一个最小端到端 smoke scenario
3. 只列出会阻塞收口或稳定化的 gap

输出要求：
- 给我一个结论
- 给我一个验证清单
- 给我一个下一步行动建议
- 如果没有 blocking gap，进入稳定化 / productization prep
```

## Practical interpretation

If a new session reads only this file, it should already understand:

- what the project is
- where the source of truth lives
- which stage is the current end state
- what to verify next
- what to avoid doing

That is the intended bootstrap behavior.

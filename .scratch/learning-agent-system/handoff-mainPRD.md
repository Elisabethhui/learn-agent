# Handoff: Learning Agent Main Thread

## Purpose

This handoff preserves the main design-to-implementation thread for the learning agent project so a fresh session can resume quickly.

The next session should treat this as a continuation of the current product/design/implementation workflow, not as a new idea.

## Current project status

The project is a production-grade learning agent that:

- clarifies vague learning targets through multi-turn dialogue
- ingests user-uploaded and external source material
- structures knowledge into a local reusable knowledge base
- supports lightweight draft extraction and canonical promotion
- teaches progressively through a five-stage curriculum
- quizzes and reviews periodically
- revises the plan when the target changes
- preserves durable learning memory
- keeps source contributions versioned, detachable, and traceable

## Core decisions already settled

### Target clarification

- Ask up to five clarification rounds when the target is unclear.
- After five unclear rounds, present 2-3 candidate targets, recommend one, and explain why.
- If the target still feels vague, prioritize learning executability after intent matching.

### Source handling

- Supported source formats: PDF, images, scanned documents, website links.
- Source material is reference material, not absolute truth.
- When source conflicts with external knowledge, the user makes the final choice.
- Low-quality source material should be downweighted and supplemented with external knowledge links.

### Knowledge base / storage

- Use a local knowledge base / LLM wiki / Obsidian-style store.
- Raw Zone stores original source material.
- Draft Zone is lightweight and should prioritize Knowledge Point, Learning Unit, and Conflict Record.
- Canonical Zone stores confirmed, stable, reusable knowledge only.
- Canonical content may keep target-related tags or views, but not target-specific primary content.

### Memory

- Memory is split into short-term and long-term.
- Long-term memory stores stable user-specific learning information such as mistakes, weak points, preferences, and durable behavior patterns.
- Short-term memory stores transient session context.
- Long-term memory should retain only stable and useful learning information.

### Curriculum

- The default curriculum has five stages:
  - Foundation
  - Core
  - Application
  - Reinforcement
  - Review
- Curriculum Orchestrator is rule-first skeleton + LLM-assisted filling.
- Checkpoint passing requires coverage, understanding, and application.
- Checkpoint failure triggers remediation before rollback.
- Review uses a fixed + adaptive hybrid frequency policy.
- Review probes are intentionally lightweight.

### Target revision

- Target revision is separate from checkpoint.
- Supported modes:
  - refine
  - branch
  - replace
- Old curriculum versions are preserved rather than overwritten.
- New target takes priority while old review items can be retained with lower priority.

### Safety and conflicts

- Only high-risk conflicts should force user interruption.
- Low-risk conflicts should default to a recommendation with user override.
- Use a three-level content safety taxonomy:
  - low risk
  - medium risk
  - high risk

### Baseline

- Generate baseline after target clarification and before curriculum planning.
- Baseline is a diagnostic vector, not a single score.
- Core baseline dimensions:
  - prerequisite mastery
  - misconception profile
  - application readiness
  - fluency / automaticity
  - help-seeking / self-regulation
  - optional representation / tool familiarity

### Evaluation

- System evaluation is separate from checkpointing.
- Use layered benchmarks covering:
  - target clarification
  - baseline placement
  - curriculum quality
  - checkpoint effectiveness
  - review retention
  - memory usefulness
  - source traceability
  - safety

### External source strategy

- External retrieval is handled through a versioned contribution graph.
- Source plugin is a detachable retrieval entrypoint.
- Each external retrieval creates an immutable contribution record.
- Canonical promotion happens only after strong source confidence or user confirmation.
- Detach and recompute must remain possible later.

## Prototype findings

The interaction prototype established the stable UI and prompt defaults:

- Ask one concrete target-clarification question at a time.
- After repeated ambiguity, surface 2-3 candidates and recommend one.
- Keep baseline prompts as a diagnostic vector, not a collapsed score.
- Keep review probes lightweight with immediate feedback and a next step.
- Make target revision explicit with `refine`, `branch`, or `replace`.
- Use a single-screen presentation with conversation, visible state, and timeline.
- Avoid wizard-style flows that hide the current state.
- Use no-source fallback in this order:
  - local knowledge base
  - curated materials
  - internet search

## Research-backed defaults

The following research-backed defaults have already been folded into the design:

- three-level domain safety taxonomy
- long-term memory retention / deletion / isolation rules
- diagnostic baseline rubric
- layered evaluation benchmark stack

The current codebase design already reflects these defaults.

## Documentation status

Primary artifacts:

- [PRD.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/PRD.md)
- [DESIGN_DRAFT.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/DESIGN_DRAFT.md)
- [CODEBASE_DESIGN.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/CODEBASE_DESIGN.md)
- [CONTEXT.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/CONTEXT.md)

Research notes:

- [research-domain-safety-taxonomy.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-domain-safety-taxonomy.md)
- [research-long-term-memory-retention.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-long-term-memory-retention.md)
- [research-baseline-rubric-scoring-items.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-baseline-rubric-scoring-items.md)
- [research-detailed-evaluation-benchmark-design.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-detailed-evaluation-benchmark-design.md)

Prototype handoff:

- [handoff-prototype.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/handoff-prototype.md)

## Implementation status

Completed issue slices:

- 01-storage-contract-and-vault-layout
- 02-target-clarification-and-baseline-vector
- 03-source-ingest-and-provenance-graph
- 04-curriculum-orchestration-and-checkpoint-loop
- 05-target-revision-and-curriculum-versioning
- 06-long-term-memory-governance
- 07-evaluation-and-traceability-harness

The latest closure work has already been applied and committed:

- commit: `42a0508` `Sync learning agent closure semantics`
- pushed to `origin/main`

## Latest closure audit results

The most recent system-level audit found the following previous gaps and then closed them in the latest commit:

- curriculum lifecycle state machine and version state separation
- independent `baseline_id`
- provenance `promote / rollback / restore / diff` minimal closure
- evaluation reading real runtime JSONL, provenance, and version history for replay/audit
- storage / vault contract synchronized across `CONTEXT.md`, `PRD.md`, `DESIGN_DRAFT.md`, and `CODEBASE_DESIGN.md`
- long-term memory delete changed to tombstone only the current version instead of wiping history

Current conclusion from the last audit:

- no blocking architecture gap remained after the closure commit
- the next step is validation, not new feature design

## Recommended next step

Run a final two-step verification:

1. Read-only alignment check
   - confirm PRD / DESIGN_DRAFT / CODEBASE_DESIGN still match the implementation
   - confirm there are no newly introduced architectural regressions

2. Minimal end-to-end scenario
   - vague target
   - no source material
   - source ingestion
   - baseline
   - curriculum generation
   - checkpoint / remediation / review
   - target revision
   - memory update
   - evaluation trace / replay

If both pass, move to final release-prep / optimization decisions rather than new architecture work.

## What the next session should do

1. Re-read `PRD.md`, `DESIGN_DRAFT.md`, and `CODEBASE_DESIGN.md`.
2. Inspect the latest implemented state after commit `42a0508`.
3. Perform a read-only final alignment check.
4. Run the minimal end-to-end scenario.
5. If everything passes, decide whether to stop or enter a small parameter-tuning round.

## Suggested skills

- `code-review` for final consistency review
- `diagnosing-bugs` only if the final check exposes a real failure
- `to-issues` only if a genuinely new implementation slice appears
- `implement` only for explicit follow-up fixes
- `handoff` again if another context refresh is needed

## Notes for the next agent

- Do not reopen settled design decisions unless a new blocking constraint appears.
- Do not expand scope while performing the final checks.
- Prefer minimal fixups over redesign.
- Keep the main thread focused on closure, not new product ideas.

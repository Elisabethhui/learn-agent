# Handoff: Learning Agent Design

## Next session focus

Continue from the current design work and prototype the user-facing interaction patterns that are still not settled on paper:

- prompt shapes
- UI presentation
- exact no-source fallback interaction order
- target clarification interaction
- baseline interaction
- review probe interaction

The user wants a throwaway prototype first, not production implementation.

## Current project state

The project is a production-grade learning agent that:

- clarifies vague learning targets through multi-turn dialogue
- ingests uploaded and external source material
- stores reusable learning assets in a local knowledge base / Obsidian-style vault
- uses lightweight draft structuring
- supports curriculum planning, checkpointing, remediation, and review
- preserves learning history when target changes
- keeps source contributions versioned, detachable, and traceable

The canonical product and architecture decisions are already captured in repo docs.

## Confirmed decisions

### Target handling

- Ask up to five clarification rounds when the target is unclear.
- After five unclear rounds, present 2-3 candidate targets, a recommended target, and the reason.
- If still vague, prioritize learning executability after intent match.

### Source handling

- Supported source formats: PDF, images, scanned documents, website links.
- Source material is reference material, not absolute truth.
- When source conflicts with external knowledge, the user makes the final choice.
- Low-quality source material should be downweighted and supplemented with external knowledge links.

### Knowledge base / memory

- Use a local knowledge base / LLM wiki / Obsidian-style store.
- Canonical Zone stores confirmed, stable, reusable knowledge.
- Draft Zone is lightweight and should prioritize Knowledge Point, Learning Unit, and Conflict Record.
- Memory is split into short-term and long-term.
- Long-term memory stores stable user-specific learning information such as mistakes, weak points, preferences, and durable behavior patterns.

### Curriculum

- Five stages: Foundation, Core, Application, Reinforcement, Review.
- Curriculum Orchestrator is rule-based skeleton plus LLM-assisted filling.
- Checkpoint passing requires coverage, understanding, and application.
- Checkpoint failure triggers remediation before rollback.
- Review uses a fixed + adaptive hybrid policy and is followed by a lightweight review probe.

### Target revision

- Target revision is separate from checkpoint.
- Modes: refine, branch, replace.
- Preserve curriculum versions rather than overwriting them.

### Safety / conflicts

- Only high-risk conflicts should force user interruption.
- Low-risk conflicts should default to a recommendation with user override.
- Canonical aliases are non-primary labels only.

### Baseline

- Baseline profile is generated after target clarification and before curriculum planning.
- Baseline should be a diagnostic vector, not a single score.
- Core dimensions:
  - prerequisite mastery
  - misconception profile
  - application readiness
  - fluency / automaticity
  - help-seeking / self-regulation
  - optional representation / tool familiarity

### Evaluation

- System evaluation is separate from checkpointing.
- Use a layered benchmark stack:
  - offline rubric evaluation
  - interactive tutoring evaluation
  - workflow evaluation
  - traceability evaluation
  - longitudinal learning evaluation

### External sources

- External retrieval is handled through a versioned contribution graph.
- Source plugin is a detachable retrieval entrypoint.
- Each external retrieval creates an immutable contribution record.
- Canonical promotion only happens after strong source confidence or user confirmation.
- Detach and recompute must be possible later.

## Files already created

- [CONTEXT.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/CONTEXT.md)
- [PRD.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/PRD.md)
- [DESIGN_DRAFT.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/DESIGN_DRAFT.md)
- [CODEBASE_DESIGN.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/CODEBASE_DESIGN.md)

## Research notes already created

- [research-domain-safety-taxonomy.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-domain-safety-taxonomy.md)
- [research-long-term-memory-retention.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-long-term-memory-retention.md)
- [research-baseline-rubric-scoring-items.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-baseline-rubric-scoring-items.md)
- [research-detailed-evaluation-benchmark-design.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/research-detailed-evaluation-benchmark-design.md)

## Codebase design status

`CODEBASE_DESIGN.md` now contains:

- module / interface / implementation / seam / adapter framing
- node breakdown
- storage format boundaries
- Obsidian vault layout
- curriculum state machine
- source plugin interface
- detach / rollback semantics
- canonical diff format
- research-backed defaults for:
  - domain safety taxonomy
  - long-term memory retention
  - baseline rubric
  - evaluation benchmark design

The remaining open items in codebase design are mostly implementation-detail questions:

- exact numeric thresholds and timing values
- token budgets
- prompt shapes
- UI presentation
- exact benchmark corpus composition

## Suggested next steps

1. Run a throwaway `/prototype` for the user-facing interaction flow.
2. Prototype the interaction surfaces that are hard to settle on paper:
   - target clarification
   - baseline profile collection
   - review probe
   - no-source fallback flow
3. Feed the prototype findings back into `PRD.md`, `DESIGN_DRAFT.md`, and `CODEBASE_DESIGN.md` if needed.
4. Then break the design into issues with `/to-issues`.

## Suggested skills

- `/prototype` for prompt shapes, UI presentation, and interaction sequencing
- `/codebase-design` for any remaining interface / seam decisions
- `/research` only if a new fact-based threshold or policy question appears
- `/to-issues` after the prototype stabilizes

## Notes for the next agent

- Do not start production implementation yet.
- Keep the prototype disposable.
- Prefer simple, observable interaction experiments over architecture-heavy code.
- When in doubt, preserve the current docs and add only deltas back into the design files.

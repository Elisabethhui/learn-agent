# Stage 5: Target Revision + Memory Governance

## Objective

Let the system adapt when the learner changes direction while preserving durable memory only for stable, validated information.

## Scope

- Target revision modes: refine, branch, replace
- Curriculum version retention
- Downgrade or preserve old review items
- Short-term vs long-term memory boundary
- Stable vs sensitive memory handling
- View / correct / delete / isolate memory behaviors
- Versioned memory promotion / supersede / archive behavior

## Non-goals

- Evaluation harness hardening
- New curriculum planning rules
- Source ingest redesign

## Dependencies

- `PRD.md`
- `DESIGN_DRAFT.md`
- `CODEBASE_DESIGN.md`
- `stage-1-runtime-shell.md`
- `stage-2-target-baseline.md`
- `stage-3-source-provenance.md`
- `stage-4-curriculum-checkpoint.md`
- `04-target-revision-and-curriculum-versioning.md`
- `06-long-term-memory-governance.md`

## UI-visible outputs

- Target revision history
- Current target / incoming target
- Curriculum version chain
- Memory state
- Stable / transient / tombstone indicators

## Backend outputs

- Target revision handler
- Curriculum version retention logic
- Versioned memory store or governance layer
- Promotion / supersede / isolate / delete semantics

## Acceptance criteria

- Target revision modes are distinct and explicit
- Old curriculum versions are preserved
- Long-term memory boundary is explicit
- Sensitive or transient memory does not leak into durable memory
- The shell remains read-only

## Forbidden responsibilities

- Do not overwrite curriculum history in place
- Do not use long-term memory as canonical knowledge storage
- Do not merge revision handling into checkpoint logic
- Do not widen the memory policy beyond the frozen contract

## Exit conditions

- Revision and memory state are stable enough for evaluation to replay and audit
- Memory governance can be inspected without reopening earlier stage design


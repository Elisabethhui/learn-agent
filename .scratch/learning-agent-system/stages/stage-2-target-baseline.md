# Stage 2: Target Clarification + Baseline

## Objective

Turn vague learning intent into a stable target record and a baseline diagnostic vector.

## Scope

- Clarification rounds with a strict cap
- Candidate target generation after repeated ambiguity
- One recommended target with a reason
- Baseline diagnostic vector generation
- Target converged status
- Read-only display of the clarification conversation and baseline result

## Non-goals

- Source ingest
- Provenance graph updates
- Curriculum orchestration
- Memory governance
- Evaluation harness work

## Dependencies

- `PRD.md`
- `DESIGN_DRAFT.md`
- `CODEBASE_DESIGN.md`
- `stage-1-runtime-shell.md`
- Frozen clarification cap and baseline rubric defaults

## UI-visible outputs

- Clarification conversation
- Candidate targets
- Recommended target
- Recommendation reason
- Target converged status
- Baseline result card with vector-style diagnostics

## Backend outputs

- Target clarification service
- Candidate ranking / recommendation result
- Baseline diagnostic snapshot
- Backend seam for provider-backed or mock-backed clarification flow

## Acceptance criteria

- Clarification respects the five-round maximum
- Ambiguity resolution produces candidates and a recommendation
- Baseline is represented as a diagnostic vector, not a single score
- The shell remains read-only
- The backend seam is clear and provider-neutral

## Forbidden responsibilities

- Do not build curriculum generation here
- Do not make source ingest decisions here
- Do not treat baseline as curriculum execution
- Do not let the UI become the inference layer

## Exit conditions

- A stable target and baseline snapshot exist for downstream curriculum planning
- Later stages can consume the target and baseline without reopening clarification design


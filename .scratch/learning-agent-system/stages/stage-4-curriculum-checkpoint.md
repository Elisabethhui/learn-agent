# Stage 4: Curriculum Orchestration + Checkpoint Loop

## Objective

Turn a stable target, baseline, and provenance-backed knowledge into a staged learning plan with checkpoints, remediation, and lightweight review.

## Scope

- Rule-first / LLM-assisted curriculum orchestration
- Five-stage curriculum
- Stage plans
- Checkpoint plans
- Review plans
- Adjustment rules
- Checkpoint pass criteria
- Remediation-before-rollback behavior
- Lightweight review probes

## Non-goals

- Target revision history management
- Memory governance details
- Evaluation harness hardening
- New source ingest mechanics

## Dependencies

- `PRD.md`
- `DESIGN_DRAFT.md`
- `CODEBASE_DESIGN.md`
- `stage-1-runtime-shell.md`
- `stage-2-target-baseline.md`
- `stage-3-source-provenance.md`
- `02-target-clarification-and-baseline-vector.md`
- `03-source-ingest-and-provenance-graph.md`

## UI-visible outputs

- Curriculum progression
- Current stage
- Checkpoint list
- Review status
- Remediation status
- Learning path surface in the runtime shell

## Backend outputs

- Curriculum orchestrator
- Stage-plan generation
- Checkpoint loop decisions
- Review probe planner
- Remediation planner

## Acceptance criteria

- Five-stage curriculum is generated in the correct order
- Checkpoint and remediation semantics are explicit
- Failure routes to remediation before rollback
- Review probes remain lightweight and distinct from full retests
- The shell remains read-only

## Forbidden responsibilities

- Do not fold target revision into checkpoint logic
- Do not turn review probes into full exams
- Do not replace source provenance with curriculum logic
- Do not reopen the frozen threshold defaults

## Exit conditions

- Curriculum state is stable enough for target revision and memory governance to build on
- Review / remediation behavior is visible and testable


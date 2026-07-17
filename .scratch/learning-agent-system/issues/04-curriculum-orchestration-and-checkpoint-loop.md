# Curriculum Orchestration and Checkpoint Loop

Status: done

## What to build

Define the end-to-end learning loop that turns a stable target and baseline into a staged curriculum, executes checkpoints, triggers remediation, and schedules review probes. This slice should preserve the rule-first / LLM-assisted curriculum shape and keep review lightweight.

## Acceptance criteria

- [x] The five-stage curriculum is represented and ordered.
- [x] Curriculum orchestration outputs stage plans, checkpoint plans, review plans, and adjustment rules.
- [x] Checkpoint pass criteria and remediation-before-rollback behavior are explicit.
- [x] Review probe behavior stays lightweight and distinct from full retesting.

## Implementation notes

- Added `learning_agent.curriculum` with the five-stage catalog, stage/checkpoint/review plans, checkpoint loop decisions, and the no-source fallback order.
- Added focused tests in `tests/test_curriculum_orchestration.py` covering ordering, plan shape, remediation-before-rollback, lightweight review probes, and fallback ordering.

## Blocked by

- [01-storage-contract-and-vault-layout.md](./01-storage-contract-and-vault-layout.md)
- [02-target-clarification-and-baseline-vector.md](./02-target-clarification-and-baseline-vector.md)
- [03-source-ingest-and-provenance-graph.md](./03-source-ingest-and-provenance-graph.md)

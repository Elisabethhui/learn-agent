# Stage 6: Evaluation + Traceability + Hardening

## Objective

Make the learning agent auditable, replayable, and release-gated without reopening earlier design contracts.

## Scope

- Layered benchmark stack
- Trace replay
- Audit support
- Source traceability checks
- Memory utility checks
- Checkpoint effectiveness measurement
- Offline vs online evaluation separation
- Release gate / hardening behavior

## Non-goals

- New primary learning features
- Reopening frozen thresholds
- Reopening target clarification or curriculum design
- Reworking source ingest or memory contracts

## Dependencies

- `PRD.md`
- `DESIGN_DRAFT.md`
- `CODEBASE_DESIGN.md`
- `stage-1-runtime-shell.md`
- `stage-2-target-baseline.md`
- `stage-3-source-provenance.md`
- `stage-4-curriculum-checkpoint.md`
- `stage-5-revision-memory.md`
- `07-evaluation-and-traceability-harness.md`
- `11-evaluation-benchmark-composition-and-release-threshold.md`

## UI-visible outputs

- Audit report
- Replay trace
- Benchmark layer status
- Version diff
- Failure reason
- Release gate or hardening status

## Backend outputs

- Evaluation harness
- Trace replay contract
- Audit record generation
- Release gate policy
- Regression gate behavior

## Acceptance criteria

- Benchmark layers are explicit and reusable
- Trace replay and audit are supported
- Source traceability is measurable
- Memory utility is measurable
- Checkpoint effectiveness is measurable
- Evaluation reads real runtime / history data rather than static blueprints

## Forbidden responsibilities

- Do not redefine the upstream stages
- Do not collapse evaluation into a single score
- Do not treat static design docs as runtime evidence
- Do not add unrelated product features

## Exit conditions

- The system can be used for final stage-by-stage reconciliation and release readiness review
- No upstream contract has to change to support evaluation


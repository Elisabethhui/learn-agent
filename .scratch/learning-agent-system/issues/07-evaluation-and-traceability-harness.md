# Evaluation and Traceability Harness

Status: done

## What to build

Define the end-to-end evaluation and traceability surface for the learning agent, including layered benchmark structure, trace replay, source provenance checks, memory utility checks, and checkpoint effectiveness measurement.

Implemented in `src/learning_agent/evaluation.py` with coverage in `tests/test_evaluation_traceability.py`.

## Acceptance criteria

- [x] The layered benchmark stack is represented.
- [x] Core metrics cover target clarification, baseline placement, curriculum quality, checkpoint effectiveness, review retention, memory usefulness, source traceability, and safety.
- [x] Traceability and replayability expectations are defined.
- [x] Offline vs online evaluation responsibilities are separated.

## Comments

- Deviated slightly from the initial harness shape: `replay()` now returns an invalid-but-inspectable snapshot instead of raising on incomplete provenance or version history, so the audit UI can surface a failure reason rather than fail closed before rendering.

## Blocked by

- [01-storage-contract-and-vault-layout.md](./01-storage-contract-and-vault-layout.md)
- [02-target-clarification-and-baseline-vector.md](./02-target-clarification-and-baseline-vector.md)
- [03-source-ingest-and-provenance-graph.md](./03-source-ingest-and-provenance-graph.md)
- [04-curriculum-orchestration-and-checkpoint-loop.md](./04-curriculum-orchestration-and-checkpoint-loop.md)
- [05-target-revision-and-curriculum-versioning.md](./05-target-revision-and-curriculum-versioning.md)
- [06-long-term-memory-governance.md](./06-long-term-memory-governance.md)

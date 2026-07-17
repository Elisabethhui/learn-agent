# Long-Term Memory Governance

Status: done

## What to build

Define the end-to-end rules for promoting, retaining, isolating, correcting, and deleting long-term memory in the learning agent. This slice should keep transient session context separate from durable user learning memory and prevent memory pollution.

## Acceptance criteria

- [x] Short-term vs long-term memory boundaries are explicit.
- [x] Stable vs sensitive memory handling is explicit.
- [x] View / correct / delete / isolate behaviors are represented.
- [x] Promotion and supersede behavior are defined with provenance.

## Implementation notes

- Added `src/learning_agent/memory_governance.py` with a versioned in-memory governance store that routes stable validated memory to long-term storage, keeps sensitive memory short-term unless explicitly requested, and isolates explicitly sensitive long-term memory.
- Added `tests/test_memory_governance.py` to pin the boundary, sensitive handling, and view/correct/delete/isolate behaviors.

## Blocked by

- [01-storage-contract-and-vault-layout.md](./01-storage-contract-and-vault-layout.md)
- [04-curriculum-orchestration-and-checkpoint-loop.md](./04-curriculum-orchestration-and-checkpoint-loop.md)

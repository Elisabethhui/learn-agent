# Data Retention and Expiration Matrix

Status: done

## What to build

Define the retention, tombstone, archive, migration, and hard-delete contract for source material, draft, canonical knowledge, short-term memory, long-term memory, events, trace, and version history.

This slice closes the lifecycle boundary question without adding business workflow logic.

## Acceptance criteria

- [x] Every major data class has an explicit lifecycle rule.
- [x] Tombstone, hard delete, archive, migration, and expiration semantics do not conflict.
- [x] User-visible and system-internal data boundaries are explicit.
- [x] Version history and provenance-preserving records are clearly protected.
- [x] The contract is usable directly by later implementation and test slices.

## Comments

- Implemented as `src/learning_agent/retention_matrix.py` with a typed matrix for data class, lifecycle surface, tombstone scope, hard delete scope, and history preservation.
- Added `tests/test_retention_matrix.py` to pin the matrix and guard against lifecycle ambiguity.
- Updated `PRD.md`, `DESIGN_DRAFT.md`, `CODEBASE_DESIGN.md`, and `CONTEXT.md` so the contract is reflected consistently across the design surface.

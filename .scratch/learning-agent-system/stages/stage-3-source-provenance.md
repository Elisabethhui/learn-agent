# Stage 3: Source Ingest + Provenance

## Objective

Make source material enter the system, remain traceable, and preserve a detachable contribution history.

## Scope

- Source ingest for PDF, image, scan, and website link
- Raw-zone routing
- Immutable contribution records
- Contribution graph lineage
- Source-vs-external conflict records
- Detach / recompute state visibility
- Read-only provenance dashboard surface

## Non-goals

- Curriculum orchestration
- Target revision
- Memory governance
- Final canonical promotion workflow beyond the minimal provenance seam

## Dependencies

- `PRD.md`
- `DESIGN_DRAFT.md`
- `CODEBASE_DESIGN.md`
- `stage-1-runtime-shell.md`
- `stage-2-target-baseline.md`
- `01-storage-contract-and-vault-layout.md`
- `08-data-retention-and-expiration-matrix.md`

## UI-visible outputs

- Source list
- Source status
- Source lineage
- Contribution records
- Detach / recompute status
- Provenance summary surface in the runtime shell

## Backend outputs

- Source ingest service
- Provenance record model
- Contribution graph updates
- Raw-zone routing
- Detach / recompute flags and transition logic

## Acceptance criteria

- Source material can enter the system
- Contribution records are immutable
- Provenance can be traced through the graph
- Detach and recompute semantics are explicit
- The shell stays read-only

## Forbidden responsibilities

- Do not build curriculum generation here
- Do not add target revision logic here
- Do not promote source ingest into a generic search/index product
- Do not let provenance write canonical truth without the contract-defined seam

## Exit conditions

- Later curriculum and evaluation stages can consume provenance state safely
- The provenance seam is stable enough for detach / rollback-aware downstream work


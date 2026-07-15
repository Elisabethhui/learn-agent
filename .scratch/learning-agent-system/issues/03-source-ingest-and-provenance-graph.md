# Source Ingest and Provenance Graph

Status: ready-for-human

## What to build

Define the end-to-end path that ingests user-uploaded or externally retrieved source material into the learning system, attaches provenance, creates contribution records, and supports detach/recompute behavior without corrupting derived knowledge.

## Acceptance criteria

- [x] Source intake covers PDF, images, scans, and website links.
- [x] Contribution records and contribution graph semantics are defined.
- [ ] Promote / detach / rollback / recompute behavior is clear.
- [x] User-choice handling for source-vs-external conflicts is represented.

## Blocked by

- [01-storage-contract-and-vault-layout.md](./01-storage-contract-and-vault-layout.md)

## Comments

- Implemented the source intake and provenance slice in `src/learning_agent/provenance.py`, with raw-zone routing, immutable contribution records, graph detach/recompute flags, and source-vs-external conflict records.
- This slice intentionally stops short of full promote / rollback behavior; that remains for the next issue.
- Added focused tests in `tests/test_source_provenance.py` and verified the full test suite with `PYTHONPATH=src python3 -m unittest discover -s tests`.

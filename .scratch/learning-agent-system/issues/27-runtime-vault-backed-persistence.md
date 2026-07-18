# Runtime Vault-Backed Persistence

Status: done

Priority: can follow after vertical slice

## What to build

Move conversation messages, runtime events, and workspace projection metadata behind a durable storage adapter that aligns with the existing vault and JSONL storage contract.

## Source references

- `PRD.md` sections `5.15` and `10A.4`
- `CODEBASE_DESIGN.md` sections `3`, `4`, and `11A`
- `CONTEXT.md` Knowledge Base glossary
- `01-storage-contract-and-vault-layout.md`

## Acceptance criteria

- [x] Runtime events are durably appended as JSONL under the approved events boundary.
- [x] Conversation messages have a durable store or explicit durable-file contract.
- [x] Projection metadata can be restored after process restart or rebuilt from durable records.
- [x] In-memory and durable adapters share the same controller-facing interfaces.
- [x] Existing storage rules for Markdown, JSONL, SQLite, and raw payloads are respected.
- [x] Tests cover write, read, restart-style reload, and projection rebuild or restore.

## Blocked by

- `19-message-event-persistence-boundary.md`
- `23-workspace-read-endpoint-and-projection.md`

## Notes

This issue should not add source ingestion or canonical promotion. It only hardens runtime persistence.

## Comments

- Completed runtime-only persistence in `src/learning_agent/runtime_persistence.py`.
- Added `VaultBackedRuntimeTurnStore` behind the existing controller-facing store interfaces.
- Runtime events append to JSONL under the approved events boundary.
- Conversation messages use a durable Markdown-backed transcript file contract.
- Runtime state/projection inputs can be reloaded and workspace projection can be rebuilt on `GET /workspace`.
- Verified restart-style reload preserves messages/events and workspace conversation.
- Tests run:
  - `python3 -m unittest tests.test_runtime_controller tests.test_message_api`
  - `PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*.py'`
- Scope guard: no source ingestion or canonical promotion was implemented.

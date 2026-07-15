# Storage Contract and Vault Layout

Status: ready-for-agent

## What to build

Define the durable storage contract for the learning agent, including markdown/frontmatter conventions, runtime event logs, indexed caches, raw source payloads, and the Obsidian vault layout. This slice should make it possible to store, locate, version, and delete learning artifacts without depending on implementation details.

## Acceptance criteria

- [x] The storage boundaries between markdown, JSONL, SQLite, and raw payloads are explicit.
- [x] The vault directory structure and file naming rules are defined.
- [x] Read/write permissions for each directory are clear.
- [x] ID, timestamp, reference, and version conventions are specified.

## Blocked by

None - can start immediately

## Comments

- Implemented the storage contract as `src/learning_agent/storage_contract.py` with explicit vault zones, file naming helpers, and access policies.
- Added tests that pin the markdown/frontmatter, JSONL, SQLite, and raw payload boundaries.
- Updated `CONTEXT.md` to reflect the finalized storage contract and vault layout only.

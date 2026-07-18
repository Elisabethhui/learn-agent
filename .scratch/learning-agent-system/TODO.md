# Learning Agent Future TODO

Status: roadmap backlog

This file lists work that is intentionally outside the current Agent Runtime MVP issues 18-30.

Use it when deciding what to grill, design, or implement after the Composer -> Agent Runtime path works.

## Current MVP Scope

Issues 18-30 are the runtime MVP:

- make the Composer submit a natural-language message
- route the turn through Agent Runtime Controller
- use Prompt Runner and Model Provider seams
- support fake/no-key operation
- append messages and runtime events
- return an updated workspace projection
- route target clarification with explicit conversation phase
- handle degraded provider/error behavior
- optionally add vault-backed runtime persistence and first real provider adapter
- review the runtime boundary

The MVP proves that the product has a real conversation loop. It does not complete the full learning system.

## Must Finish Before Serious Product Use

- [ ] Durable runtime persistence beyond in-memory stores.
- [ ] Restart recovery for conversation messages, runtime events, and workspace projections.
- [ ] Real model provider adapter with fake/no-key fallback preserved.
- [ ] Provider settings surface or configuration contract.
- [ ] Runtime event summaries in History backed by real events.
- [ ] End-to-end smoke for Composer submit -> assistant reply -> updated workspace state.

## Source and Knowledge Base Roadmap

- [ ] Obsidian-compatible vault adapter for Markdown/frontmatter records.
- [ ] JSONL event writer and reader for durable runtime logs.
- [ ] SQLite index rebuild path for derived lookup/search.
- [ ] Source upload/import UI for PDF, image, scan, and URL sources.
- [ ] Source plugin host with detect/fetch/normalize/attach/refresh/detach.
- [ ] Raw Zone materialization for original payloads.
- [ ] Normalized source records with provenance references.
- [ ] Draft Zone materialization for knowledge points, learning units, and conflict records.
- [ ] Canonical promotion workflow with version history and rationale.
- [ ] Detach, recompute, rollback, restore, and purge operations.

## Learning Flow Roadmap

- [ ] Full baseline assessment as a diagnostic vector.
- [ ] Baseline-to-curriculum planning using target, sources, canonical knowledge, and memory.
- [ ] Five-stage curriculum generation with source-backed learning units.
- [ ] Checkpoint execution and scoring.
- [ ] Remediation execution before rollback.
- [ ] Review probe scheduling and lightweight review turns.
- [ ] Target revision flow for refine, branch, and replace.
- [ ] Curriculum lifecycle transitions: draft, active, paused, completed, abandoned, archived.

## Memory and Personalization Roadmap

- [ ] Short-term memory storage and expiration.
- [ ] Long-term memory promotion gate with validation count.
- [ ] Memory correction and supersede behavior.
- [ ] Memory delete and isolate controls.
- [ ] Sensitive memory handling and explicit retention consent.
- [ ] Memory usefulness evaluation against future planning quality.

## UI Roadmap

- [ ] Materials Library wired to real source and contribution records.
- [ ] Learning Path wired to real curriculum and checkpoint state.
- [ ] History wired to real event, version, evaluation, and provenance summaries.
- [ ] Settings wired to real provider config, import/export, lifecycle, and memory controls.
- [ ] User-facing degraded/fake/no-key provider indicators.
- [ ] Import/export flows that remain lightweight and do not take over the workspace.
- [ ] Optional detailed audit/replay views kept secondary and collapsed by default.

## Operations and Deployment Roadmap

- [ ] Server entrypoint beyond local WSGI shell.
- [ ] Fixed local display port policy: use `4170` as the single default port for workspace and runtime shells; restart the same port instead of auto-rotating to new ones when occupied.
- [ ] Environment/config contract for vault path, provider mode, provider credentials, and runtime policy overrides.
- [ ] Health check endpoint.
- [ ] Local deployment guide.
- [ ] Packaging or process runner for local use.
- [ ] Backup/export/migration docs for the vault.
- [ ] Release smoke checklist.

## Evaluation and Hardening Roadmap

- [ ] Trace replay from real runtime event logs.
- [ ] Evaluation harness wired to real version history and provenance records.
- [ ] Regression pack for target clarification, baseline placement, curriculum quality, checkpoint effectiveness, review retention, memory usefulness, source traceability, and detach/rollback correctness.
- [ ] Release gate using frozen benchmark floors.
- [ ] Browser E2E for target clarification -> baseline -> learning path -> history/settings.
- [ ] Boundary review after each major phase.

## Future Grill Topics

Use `grill-with-docs` again when starting any of these larger phases:

1. Source ingestion and vault materialization.
2. Draft/canonical promotion and conflict resolution.
3. Full baseline and curriculum planning.
4. Checkpoint, review, and remediation loop.
5. Memory governance UI and retention operations.
6. Import/export and deployment.
7. Evaluation, trace replay, and release hardening.

For each future grill, update `PRD.md`, `CODEBASE_DESIGN.md`, create an ADR only if the decision is hard to reverse, and then split a new issue sequence.

## Do Not Accidentally Pull Into MVP

- [ ] Multi-user accounts or login.
- [ ] Full source extraction from Composer.
- [ ] Deep provenance graph as the main UI.
- [ ] Full trace replay as a primary UI surface.
- [ ] Streaming token output.
- [ ] Background async job runner.
- [ ] Complex import/export wizard.
- [ ] Production deployment before the local runtime path is stable.

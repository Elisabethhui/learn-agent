# Stage 1: Runtime Shell

## Objective

Make the learning agent visible before it becomes smart. This stage establishes the minimal runtime shell, the adapter seam, and the read-only dashboard surface that later stages will feed.

## Scope

- Minimal runtime state model
- Minimal runtime event log
- Adapter boundary placeholder for backend runtime access
- Single-screen dashboard shell
- Read-only visibility for:
  - current target
  - baseline
  - curriculum state
  - memory state
  - source / provenance state
  - event timeline

## Non-goals

- Target clarification logic
- Baseline assessment logic
- Curriculum orchestration logic
- Source ingest logic
- Memory governance logic
- Evaluation / audit logic

## Dependencies

- `PRD.md`
- `DESIGN_DRAFT.md`
- `CODEBASE_DESIGN.md`
- `01-storage-contract-and-vault-layout.md`
- Frozen runtime contract defaults for retention, token budgets, thresholds, and benchmark policy

## UI-visible outputs

- Single-page dashboard
- Primary state blocks for the six runtime surfaces
- Visible event timeline
- Clear indication that the shell is read-only

## Backend outputs

- Runtime state schema
- Runtime event schema
- Adapter interface placeholder
- Mock or in-memory runtime provider compatible with the future real provider

## Acceptance criteria

- Dashboard renders successfully
- All six runtime surfaces are visible
- Event timeline is visible and populated
- Adapter seam is explicit
- Mock and future real providers share the same schema
- The shell does not contain business logic

## Forbidden responsibilities

- Do not implement target clarification
- Do not implement baseline computation
- Do not implement curriculum planning
- Do not implement source ingestion or provenance decisions
- Do not directly call model providers from the shell

## Exit conditions

- The UI shell is stable enough for later stages to display real state
- The adapter boundary is frozen enough that later stages can fill in services without changing the shell contract


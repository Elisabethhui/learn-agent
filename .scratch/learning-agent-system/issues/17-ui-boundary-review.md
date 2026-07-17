# UI Boundary Review

Status: ready-for-agent

## What to build

Review the implemented learning workspace UI against the PRD, Codebase Design, and accepted Variant A handoff. This is a review and correction slice after the UI implementation issues are complete.

## Source references

- `PRD.md`
- `CODEBASE_DESIGN.md`
- `handoff-ui-variant-a.md`
- Implemented UI diff from issues 12 through 16

## Acceptance criteria

- [ ] The homepage remains conversation-first.
- [ ] The sidebar navigation remains the primary page-switching mechanism.
- [ ] Materials, Learning Path, History, and Settings remain independent views.
- [ ] Baseline, checkpoint, review, memory, provenance, revision, evaluation, and runtime policy have appropriate user-facing summaries.
- [ ] Deep provenance graph, detailed audit, full trace replay, login, multi-user features, and complex import/export are not promoted into the homepage.
- [ ] The UI reads runtime state through the intended boundary.
- [ ] The UI does not implement target clarification, curriculum orchestration, provenance decisions, memory governance, or evaluation logic directly.
- [ ] Chinese-first and English mode are both covered.

## Blocked by

- `13-workspace-conversation-home.md`
- `14-materials-library-view.md`
- `15-learning-path-view.md`
- `16-history-and-settings-views.md`

## Notes

Run this after the implementation issues are complete. Treat findings as corrections to product boundaries, not a reason to reopen Stage 1-6 architecture.

## Comments


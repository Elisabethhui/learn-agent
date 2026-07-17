# History and Settings Views

Status: ready-for-agent

## What to build

Implement the History and Settings auxiliary views for the learning workspace.

History should preserve long-running learning context. Settings should contain language and preference controls plus entry points for memory, retention, import/export, and runtime policy summaries.

## Source references

- `PRD.md`
- `CODEBASE_DESIGN.md`
- `handoff-ui-variant-a.md`

## Acceptance criteria

- [ ] History is reachable from the sidebar.
- [ ] History shows target revision records.
- [ ] History shows curriculum version history.
- [ ] History shows runtime event summary.
- [ ] History shows evaluation / release-gate summary without exposing detailed audit by default.
- [ ] Settings is reachable from the sidebar.
- [ ] Settings supports Chinese / English interface switching.
- [ ] Settings exposes import/export management as an entry point.
- [ ] Settings exposes learning-memory management as an entry point.
- [ ] Settings exposes data lifecycle / retention as a summary.
- [ ] Settings exposes runtime policy / token budget as a summary.
- [ ] Settings does not introduce first-version login or multi-user account semantics.

## Blocked by

- `12-learning-workspace-app-shell.md`

## Notes

History and Settings are auxiliary. They should not compete with the homepage conversation.

## Comments


# Learning Path View

Status: ready-for-agent

## What to build

Implement the Learning Path as an independent view in the learning workspace. The path should show the staged curriculum, current position, checkpoint state, review state, and remediation state. Path nodes should allow the learner to continue the conversation from that learning point.

## Source references

- `PRD.md`
- `CODEBASE_DESIGN.md`
- `handoff-ui-variant-a.md`

## Acceptance criteria

- [ ] The Learning Path view is reachable from the sidebar.
- [ ] The view shows the five stages: Foundation, Core, Application, Reinforcement, Review.
- [ ] The current stage is visually identifiable.
- [ ] Path nodes expose a continue-conversation action.
- [ ] Curriculum lifecycle state is visible separately from version history.
- [ ] Checkpoint state is visible.
- [ ] Review state is visible.
- [ ] Remediation is represented as the step before rollback.
- [ ] The view does not own source extraction, target clarification, or curriculum business logic.

## Blocked by

- `12-learning-workspace-app-shell.md`

## Notes

The learning path is a working view, not the homepage's main visual. Keep it reachable, clear, and action-oriented.

## Comments


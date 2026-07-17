# Learning Workspace App Shell

Status: ready-for-agent

## What to build

Implement the production UI shell for the accepted Variant A learning workspace. The shell should provide a simple two-column application layout with a fixed left sidebar and a right content area that switches between workspace, materials, learning path, history, and settings.

This issue only builds the app shell and navigation structure. It should not implement the full page details for each view.

## Source references

- `PRD.md`
- `CODEBASE_DESIGN.md`
- `handoff-ui-variant-a.md`
- `ui_structure_prototype.py` as throwaway reference only

## Acceptance criteria

- [ ] The default route/view is Learning Workspace / 学习工作台.
- [ ] The sidebar contains Learning Workspace, Materials Library, Learning Path, History, and Settings.
- [ ] Selecting a sidebar item changes the main content area without exposing unrelated runtime internals.
- [ ] Chinese-first labels are present, with an English language mode supported by the shell.
- [ ] Import/export are visible only as lightweight entry points.
- [ ] The shell remains read-only with respect to learning-agent business logic.
- [ ] The implementation does not copy prototype code directly.

## Blocked by

None - can start immediately

## Notes

The shell is the product container. Keep it calm and sparse. Avoid adding login, multi-user account UI, deep provenance graphs, or detailed audit panels here.

## Comments


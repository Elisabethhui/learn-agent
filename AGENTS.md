# AGENTS.md

## Non-trivial work protocol

Before implementing any non-trivial task:

1. Perform Unknown Discovery.
2. List architecture uncertainties.
3. Ask only decision-changing questions.
4. Create an implementation plan.
5. Record deviations.

## Agent skills

### Issue tracker

Issues and PRDs for this repo live as markdown files under `.scratch/`. External PRs are not a triage surface. See `docs/agents/issue-tracker.md`.

### Triage labels

The triage roles map directly to the default label strings: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, and `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

This repo uses a single-context layout: one root `CONTEXT.md` plus `docs/adr/` if needed. See `docs/agents/domain.md`.

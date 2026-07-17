# Materials Library View

Status: ready-for-agent

## What to build

Implement the Materials Library as an independent view in the learning workspace. It should expose source material status and trust-related metadata without becoming a generic file manager.

## Source references

- `PRD.md`
- `CODEBASE_DESIGN.md`
- `handoff-ui-variant-a.md`

## Acceptance criteria

- [ ] The Materials view is reachable from the sidebar.
- [ ] The view lists source materials.
- [ ] Each material shows source type, ingest status, origin URI, and authorization scope.
- [ ] Supported source types are visible: PDF, image, scan, URL.
- [ ] Raw -> Draft -> Canonical processing is represented as a compact state summary.
- [ ] Contribution records are visible as a compact list.
- [ ] Provenance is summarized through contribution state, confidence, detach state, and recompute state where available.
- [ ] The view does not expose a deep provenance graph by default.
- [ ] The view does not become a generic file manager.

## Blocked by

- `12-learning-workspace-app-shell.md`

## Notes

Use the existing provenance and source-state structures as the product data boundary. Do not make the UI decide canonical truth.

## Comments


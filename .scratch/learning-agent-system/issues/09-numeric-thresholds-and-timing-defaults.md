# Numeric Thresholds and Timing Defaults

Status: done

## What to build

Freeze the runtime defaults that affect learning-agent decisions so later implementation and tests use a single source of truth for confidence thresholds, conflict escalation, review cadence, memory decay and expiration timing, and checkpoint pass/fail thresholds.

## Acceptance criteria

- [x] Every key runtime threshold has a default value.
- [x] Thresholds drive later implementation and regression tests.
- [x] No concept is assigned conflicting numeric defaults across the design surface.
- [x] Defaults are split into configurable policy values and stable constants where appropriate.
- [x] The PRD, design draft, codebase design, and context docs reflect the same frozen defaults.

## Frozen defaults

| Area | Default | Trigger | Degradation / fallback |
|---|---|---|---|
| Target clarification | max 5 rounds | If the target is still vague after 5 rounds, fall back to candidate targets | Present 2-3 candidates and recommend one |
| Candidate confidence | 0.66 / 0.55 / 0.44 | Used when ranking fallback target candidates | Lower-confidence candidates are less preferred |
| Conflict confidence | 0.70 | Below this, the system should not auto-trust a conflict outcome | Use recommendation-first handling with user override |
| Conflict escalation | 0.60 | Below this, or on repeated/high-risk conflicts, escalate to the user | Ask the user to decide |
| Review cadence | 1 / 3 / 2 / 7 / 14 days by stage | Foundation / Core / Application / Reinforcement / Review | Keep the review probe lightweight |
| Review probe | max 1 prompt, immediate feedback, no full retest | Used for all staged review probes | Do not expand into a full checkpoint |
| Memory decay | short-term TTL 24h; clarification candidates 48h; draft soft-decay 7d; long-term soft-decay 90d; long-term expiration none | Used by memory routing and retention decisions | Keep durable memory unless contradicted or superseded |
| Memory promotion | 2 validations | Stable memory can promote after repeated validation or user confirmation | Stay in short-term memory otherwise |
| Checkpoint pass | coverage 0.80; understanding 0.75; application 0.70 | All three must meet threshold for pass | Trigger remediation before rollback |
| Checkpoint rollback | remediation before rollback | On checkpoint failure | Retry only after remediation |

## Notes

- `target clarification max rounds`, `review probe max prompts`, and `checkpoint rollback order` are treated as stable constants.
- Thresholds that may need deployment tuning remain configurable, but their defaults are frozen here and in the runtime policy module.

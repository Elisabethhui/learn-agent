# Token Budgets for Extraction, Summarization, Review

Status: done

## What to build

Freeze phase-specific token budgets for the learning agent so later implementation can enforce cost ceilings, degrade gracefully when a phase runs short, and keep UI behavior aligned with runtime cost control.

## Acceptance criteria

- [x] Every key phase has a frozen token budget upper limit.
- [x] Budget exhaustion has an explicit downgrade path.
- [x] The design distinguishes token-saving phases from quality-first phases.
- [x] Backend behavior and UI behavior are both covered by the frozen policy.
- [x] The PRD, design draft, and codebase design reflect the same budget contract.

## Frozen defaults

| Phase | Budget | Priority | Degradation / fallback |
|---|---|---|---|
| Source intake | 0 tokens | Token-saving | Metadata-only intake; do not spend model tokens on routing or validation |
| Extraction | 2048 tokens | Quality-first | Chunk-by-chunk extraction; preserve raw payload and mark the result partial if needed |
| Summarization | 1024 tokens | Quality-first | Compress to bullet points; preserve citations and avoid cross-source synthesis when constrained |
| Draft assembly | 1536 tokens | Quality-first | Emit knowledge-point skeletons; defer canonical rewriting when the budget is tight |
| Review probe | 256 tokens | Token-saving | Ask one short question with immediate feedback and no full retest |
| Evaluation | 768 tokens | Token-saving | Run sampled trace-based evaluation and skip exhaustive benchmark expansion |

## Policy notes

- Token-saving phases are `source intake`, `review probe`, and `evaluation`.
- Quality-first phases are `extraction`, `summarization`, and `draft assembly`.
- UI should expose whether a phase completed in partial, compressed, lightweight, or sampled mode.
- Backend should stop at the frozen ceiling instead of silently expanding the call size.

## Implementation notes

- Added token budget policy helpers to `learning_agent.runtime_policy`.
- Added regression coverage for the frozen budget table and helper behavior.
- Updated the design docs so the budget contract is no longer an open question.


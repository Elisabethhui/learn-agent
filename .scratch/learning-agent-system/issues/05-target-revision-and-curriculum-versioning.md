# Target Revision and Curriculum Versioning

Status: done

## What to build

Define the end-to-end behavior when a learner changes direction mid-stream. This slice should preserve old curriculum versions, support refine / branch / replace behavior, and make the transition explicit without destroying prior history.

## Acceptance criteria

- [x] Target revision modes are distinct and well-defined.
- [x] Old curriculum versions are preserved.
- [x] Old review items can be retained with lower priority.
- [x] The flow for re-entering clarification on a new vague target is defined.

## Implementation notes

- Added `learning_agent.curriculum.TargetRevisionHandler` plus versioned curriculum and review-item types to preserve history across `refine`, `branch`, and `replace`.
- Added focused tests in `tests/test_target_revision.py` covering mode semantics, version preservation, review-item downgrading, and clarification re-entry.

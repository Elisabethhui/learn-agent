# Target Clarification and Baseline Vector

Status: implemented

## What to build

Define the end-to-end path that takes a vague learning target and turns it into a stable target record plus a baseline diagnostic vector. This slice should cover clarification rounds, candidate target generation, recommendation behavior, and baseline placement signals.

## Acceptance criteria

- [x] The target clarification flow is explicit, including the five-round maximum.
- [x] The fallback behavior after repeated ambiguity is defined.
- [x] The baseline profile is represented as a diagnostic vector, not a single score.
- [x] Baseline dimensions and their curriculum placement implications are defined.

## Blocked by

- [01-storage-contract-and-vault-layout.md](./01-storage-contract-and-vault-layout.md)

## Implementation

- Added `learning_agent.target_intake` with clarification rounds, fallback candidate generation, recommendation selection, baseline diagnostic vector, and curriculum placement derivation.
- Added focused tests for the five-round cap, candidate fallback, stable-target resolution, and diagnostic baseline placement.

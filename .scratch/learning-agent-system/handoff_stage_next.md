# Handoff: Stage 1-6 Completed, Next Step Guidance

## Purpose

This document hands off the current state after the six stage contracts have been created and the Stage 1-6 implementation prompts have been executed in separate sessions.

It is meant to help a fresh session answer the next question:

- what to verify next
- how to use the stage contracts
- what to do after Stage 1-6 are all complete

## Current situation

Completed artifacts:

- PRD
- DESIGN_DRAFT
- CODEBASE_DESIGN
- Stage 1-6 implementation prompts
- Stage 1-6 stage contract markdown files
- stage-level implementation outputs and point MD summaries

Important interpretation:

- The stage contract files are not the original source of truth.
- They are the post-hoc acceptance anchors for the completed stage work.
- The implementation outputs and point MD files are the factual record of what was actually built.
- Final verification should compare the implementation facts against the stage contracts and the higher-level PRD / design docs.

## What the next session should do first

1. Verify each stage against its stage contract.
2. Verify the implementation facts against PRD, DESIGN_DRAFT, and CODEBASE_DESIGN.
3. Only report blocking gaps that affect the ability to close the system.
4. If no blocking gaps remain, move to final end-to-end verification and then closure.

## Stage contract usage

Use each stage contract as the local acceptance checklist for that stage.

For every stage, check:

- objective satisfied
- scope matched
- non-goals respected
- UI-visible outputs present
- backend outputs present
- acceptance criteria satisfied
- forbidden responsibilities not violated
- exit conditions reached

If the implementation and the contract differ:

- if the difference is non-blocking, record it as a deviation
- if the difference affects the main chain, treat it as a blocking gap
- if the contract is the problem, do not silently ignore it; compare it back to PRD / design before changing the contract

## What the UI should show after all stages are done

The final system should make the following visible in the UI or runtime shell:

- current target
- baseline diagnostic vector
- source / provenance state
- curriculum / stage / checkpoint state
- review / remediation state
- target revision history
- long-term memory state
- evaluation / trace / audit state

The key point is that the user should be able to see the system's learning state evolve, not just the final output.

## Recommended next workflow

### Step 1: Stage closure audit

Run a final audit over Stage 1-6.

The audit should:

- compare implementation facts to stage contracts
- compare implementation facts to PRD / DESIGN_DRAFT / CODEBASE_DESIGN
- identify any blocking gaps
- avoid reopening already frozen contracts unless a real mismatch exists

### Step 2: Minimal end-to-end scenario

Run one complete smoke scenario across the full chain.

Suggested flow:

- vague target
- target clarification
- baseline
- source ingest
- provenance
- curriculum
- checkpoint / review
- target revision
- memory update
- evaluation trace

This should confirm that the whole chain is visible, connected, and auditable.

### Step 3: Decide the next mode

If the system passes the audit and smoke test:

- enter stabilization / productization mode
- fix only non-blocking polish or small defects
- do not reopen the stage architecture

If the system fails:

- fix only the blocking gap
- return to the specific stage that owns the gap
- do not create new broad design work

## What to do after closure

If Stage 1-6 are truly complete and the system is consistent, the next work should usually be one of these:

- stabilization and cleanup
- UX polish on the visible runtime shell
- small bug fixes found during end-to-end validation
- benchmark / regression hardening
- release preparation
- documentation cleanup

The next work should not be:

- reopening the stage architecture
- redesigning the frozen contracts
- expanding scope before the main chain is verified

## Practical guidance for a new session

The new session should not start by re-deriving the whole project.
It should start by answering:

1. Which stage contracts are satisfied?
2. Which implementation outputs prove that?
3. Is the end-to-end chain closed?
4. Are there blocking gaps?
5. If no, what is the smallest stabilization step?

## Final interpretation

The stage contract files are the acceptance scaffolding.
The point MD / implementation summaries are the execution record.
The next step is to reconcile the two, then either close the project phase or fix the remaining blocking gap.


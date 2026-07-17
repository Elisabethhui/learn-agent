# Handoff: Learning Agent Stage Plan After Issues 1-4

## Purpose

This document is the continuation handoff after the first contract-frozen batch has been completed and validated.

It is meant for a fresh session to resume the project without rereading the full discussion history.

## Current status

Completed and validated:

- Issue 1: data retention and expiration matrix
- Issue 2: numeric thresholds and timing defaults
- Issue 3: token budgets for extraction, summarization, and review
- Issue 4: evaluation benchmark composition and release threshold

Current conclusion:

- The core contract layer is now frozen enough to start Stage 1 implementation.
- The next work is not more architecture design for the main flow.
- The next work is to make the system visible, then connect the visible shell to the frozen contracts.

## What remains unclear after Issues 1-4

The remaining questions are not about the main product idea. They are about how to turn the frozen contracts into an implementation sequence that does not drift.

### Remaining questions

1. What should Stage 1 UI look like exactly?
   - single-screen dashboard layout
   - information hierarchy
   - which state blocks are primary vs secondary
   - how much should be visible by default

2. How do we prevent mock data from diverging from the real provider?
   - mock and real outputs must share one schema
   - adapter boundaries must be frozen early

3. How do we reduce repeated context loading for each `/implement`?
   - do not reload the entire PRD/DESIGN/CODEBASE every time
   - use stage capsule + issue capsule instead

4. How do we prevent the next stages from reopening frozen contracts?
   - each stage must consume frozen contracts, not redesign them
   - each issue must stay inside its own scope

## Recommended working model

Use this model:

- Stage-level planning happens once.
- Stage 1 starts with a throwaway prototype.
- The prototype is compressed into a Stage 1 capsule.
- Each issue then runs as a fresh `/implement` session with only:
  - the stage capsule
  - the single issue capsule
  - the frozen contract references it needs
- After each issue, run a dedicated review.
- After a stage closes, create a handoff and move to the next stage.

This is the safest way to reduce token waste and avoid boundary drift.

## Stage 1 to Stage 6 summary

### Stage 1: Backend shell + UI shell

Goal:

- Make the system visible before making it smart.

What to do:

- define the minimal runtime state model
- define the minimal event log structure
- define the Agent adapter interface placeholder
- build a single-screen dashboard
- show:
  - current target
  - baseline
  - curriculum state
  - memory state
  - source / provenance state
  - event timeline
- allow stub/mock data, but keep the schema production-grade
- keep mock and real providers structurally identical

Non-goals:

- do not implement target clarification logic
- do not implement baseline logic
- do not implement curriculum business logic
- do not expand into source ingest or memory governance

Main risk:

- turning the shell into a hidden business-logic implementation

### Stage 2: Target clarification + baseline

Goal:

- turn vague intent into an executable target and baseline profile.

What to do:

- ask one concrete clarification question at a time
- support repeated clarification rounds
- surface candidate targets and one recommended target when ambiguity persists
- generate a baseline diagnostic vector
- show the clarification conversation and baseline result in the UI

Non-goals:

- do not build curriculum
- do not build source ingest
- do not build memory details
- do not expand into evaluation

Main risk:

- collapsing clarification and baseline into one vague flow

### Stage 3: Source ingest + provenance

Goal:

- make source material enter the system and remain traceable.

What to do:

- ingest sources
- normalize and attach them
- record provenance
- establish the minimal Draft Zone
- show source list, source state, parsing result, and contribution trace in the UI

Non-goals:

- do not build curriculum generation
- do not build target revision
- do not expand into memory governance

Main risk:

- turning source ingest into a generic search/index system

### Stage 4: Curriculum + checkpoint + review

Goal:

- make the system behave like a teacher.

What to do:

- generate curriculum
- define stage / checkpoint / learning unit
- define review probe and remediation
- show learning path and checkpoint status in the UI

Non-goals:

- do not add target revision logic here
- do not add memory governance details here
- do not build the final evaluation system yet

Main risk:

- overbuilding the curriculum system into a full course platform

### Stage 5: Target revision + memory governance

Goal:

- let the system adapt to changing targets while preserving only durable memory.

What to do:

- support refine / branch / replace
- preserve curriculum history
- keep long-term memory stable and useful only
- distinguish stable / transient / tombstone
- show revision history and memory state in the UI

Non-goals:

- do not expand into evaluation hardening
- do not collapse revision and memory into one module

Main risk:

- storing too much memory or overwriting history

### Stage 6: Evaluation + traceability + hardening

Goal:

- make the system auditable, replayable, and stable.

What to do:

- produce evaluation traces
- support replay and audit
- support version diff
- support minimal rollback / detach / restore semantics
- show audit report, trace, diff, failure reason, and recovery path in the UI

Non-goals:

- do not reopen already frozen contracts
- do not redesign earlier stages

Main risk:

- turning evaluation into a new architecture project

## What should happen before each `/implement`

For every stage issue:

1. Create a stage capsule.
2. Create a single issue capsule.
3. Feed only those capsules plus the frozen contract references into `/implement`.
4. Keep the issue scope narrow.
5. Require a dedicated review after completion.

## Stage capsule contents

Each stage capsule should include:

- stage goal
- stage non-goals
- frozen dependencies
- visible UI requirements
- required schemas
- acceptance criteria
- explicit risks

## Issue capsule contents

Each issue capsule should include:

- issue title
- exact objective
- dependencies
- output schema
- non-goals
- acceptance criteria
- review expectations

## Prototype guidance for Stage 1

Before implementing Stage 1, run a throwaway prototype to answer one question:

> What should the single-screen dashboard layout look like so the user can understand the current learning state at a glance?

The prototype should be split into four small questions:

1. Information grouping
   - which blocks belong together
   - which blocks are primary

2. Layout options
   - left/right split
   - top status bar + middle view + bottom timeline
   - single-column card flow

3. Density testing
   - does current target stay visible
   - does baseline get hidden
   - does timeline become too heavy

4. Freeze one UI contract
   - what stays fixed in the implementation
   - what is expandable later

Prototype non-goals:

- do not implement business logic
- do not connect real APIs
- do not solve target clarification or baseline computation here

## How to reduce context load

Use three layers of context instead of rereading everything every time:

### 1. Global stable summary

Keep only the already-frozen project decisions and one-line references to the main docs.

### 2. Stage capsule

Keep the current stage goal, UI requirements, non-goals, and acceptance criteria.

### 3. Issue capsule

Keep only the current issue scope and the exact schema / boundary needed to implement it.

Recommended loading rule:

- `/implement` reads the stage capsule and the issue capsule.
- It does not reread the entire historical conversation.
- It only reads the full docs when a decision genuinely depends on them.

## How to prevent scope drift

Hard rules:

- do not let a stage reopen frozen contracts
- do not let an issue expand into neighboring stages
- do not invent new state machines, services, pages, or pipelines
- do not convert a contract-freezing issue into a full architecture redesign

Review rule:

- if a change introduces a new concept, new lifecycle state, or new execution mechanism, treat it as scope drift unless the docs already froze it

## Recommended next step

1. Run Stage 1 UI prototype.
2. Compress the prototype result into a Stage 1 capsule.
3. Start Stage 1 implementation in a fresh `/implement` session.
4. Keep each issue isolated.
5. After each issue, run a dedicated review and then hand off to the next stage.

## Suggested prompt style for the next session

When opening the next window, use this pattern:

- load the stage capsule
- load the single issue capsule
- state the exact non-goals
- require a small implementation plan
- require deviations to be recorded

Do not restart the whole design conversation.


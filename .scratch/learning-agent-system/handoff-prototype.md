# Handoff: Learning Agent Prototype Findings

## Context

This handoff transfers the results of the throwaway interaction prototype for the learning agent project.

The prototype was created to validate interaction quality, not to implement production behavior.

Relevant design sources already exist in the main thread:

- [PRD.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/PRD.md)
- [DESIGN_DRAFT.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/DESIGN_DRAFT.md)
- [CODEBASE_DESIGN.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/CODEBASE_DESIGN.md)

Relevant prototype artifacts:

- [prototype/index.html](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/prototype/index.html)
- [prototype/README.md](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/prototype/README.md)

## What was built

A single-page throwaway prototype that simulates the learning agent interaction flow across five scenarios:

- vague target clarification
- no-source fallback
- baseline profile collection
- review probe
- target revision

The prototype exposes three UI presentation modes:

- `chat`
- `panel`
- `timeline`

The page is static and local-only. It does not implement production retrieval, planning, memory, or persistence.

## What the prototype validated

### Stable prompt shapes

- Ask one concrete target-clarification question at a time.
- After repeated ambiguity, present 2-3 candidate targets plus one recommendation.
- Treat baseline as a diagnostic vector, not a single score.
- Keep review probes lightweight, with immediate feedback and a next step.
- Make target revision explicit with `refine`, `branch`, or `replace`.

### Stable UI presentation

- A single screen with conversation, visible state, and a timeline is easier to inspect than a wizard.
- State visibility matters for this product.
- The prototype is easier to reason about when the current state is always visible.

### Stable no-source fallback order

- `local knowledge base -> curated materials -> internet search`

### Stable target revision behavior

- The system should pause the current path when target changes.
- The system should explicitly preserve the old curriculum version.
- The new target should re-enter clarification if still vague.

## What looked unstable

- Multi-part onboarding prompts that ask for target, constraints, and source context at once.
- Baseline prompts that collapse several dimensions into one score.
- Review prompts that drift into a full retest.
- Target revision prompts that do not explain what happens to the old curriculum version.
- Wizard-style UI that hides the current state.

## Prototype evidence to preserve

The main thread should preserve the following evidence from the prototype:

- scenario list
- prompt shapes
- output samples
- state transitions
- failure modes / unstable patterns

The prototype source of truth is the static page:

- [prototype/index.html](/Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/prototype/index.html)

## What was already written back to the design docs

The prototype findings were already reflected into the main design artifacts:

- PRD: removed `Prompt shapes` and `UI presentation` from open questions and added a prototype verdict section.
- DESIGN_DRAFT: added prototype findings and narrowed the interaction defaults.
- CODEBASE_DESIGN: added prototype findings and narrowed remaining open questions.

If the main thread revises the design further, those documents should stay the primary place for durable decisions.

## What has not been done

- No production implementation.
- No real LLM integration.
- No source retrieval implementation.
- No baseline computation implementation.
- No curriculum engine implementation.
- No persistence or memory system.
- No issue decomposition.
- No second-round prototype yet.

## Recommended next steps in the main thread

1. Re-read the updated design docs together with this handoff.
2. Decide whether the remaining unknowns are interaction questions or implementation questions.
3. If interaction questions remain, run a second lightweight prototype.
4. If the interaction is stable enough, move to `/to-issues`.
5. After issue slicing, only then enter `/implement`.

## Open questions still worth checking

- Whether any prompt wording needs a second interaction pass.
- Whether any UI state presentation should be simplified further.
- Whether any remaining design questions are truly architectural, or just implementation detail.

## Suggested skills

- `handoff` for compacting results into a durable transfer note.
- `prototype` if the main thread decides to do a second interaction test.
- `research` if a remaining question is factual and should be verified before design changes.
- `to-issues` once the interaction and design are stable enough to split into work items.
- `implement` only after the design has been stabilized and split.

## Short verdict

The prototype suggests the interaction model is directionally sound.

The safest current default is:

- clarify target in small steps
- use diagnostic baseline, not score-based baseline
- keep review probes lightweight
- make no-source fallback explicit
- make target revision explicit
- keep state visible in the UI


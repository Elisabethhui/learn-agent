# Learning Agent PRD

Status: Draft

## 1. Summary

Build a production-grade learning agent that helps a user clarify an intended learning target, ingest source material, structure knowledge into a local reusable knowledge base, teach progressively, quiz and review periodically, revise the plan when the target changes, and retain durable learning memory.

## 2. Product Goals

- Help users clarify vague learning intent into an actionable target.
- Convert uploaded or external source material into a local reusable knowledge base.
- Minimize token usage through lightweight structuring.
- Support long-term learning through checkpointing, remediation, and review.
- Preserve learning history when the target changes.
- Keep source contributions versioned, detachable, and traceable.

## 3. Non-goals

- This is not a single-turn Q&A bot.
- This is not a full course marketplace.
- This is not a multi-user platform in the first version.

## 4. Confirmed Domain Model

- `Target`
- `Source Material`
- `Raw Zone`
- `Draft Zone`
- `Canonical Zone`
- `Knowledge Point`
- `Learning Unit`
- `Conflict Record`
- `Short-term Memory`
- `Long-term Memory`
- `Curriculum Orchestrator`
- `Stage`
- `Stage Plan`
- `Target Revision`
- `Curriculum Version`
- `Checkpoint`
- `Review`
- `Remediation`
- `Review Probe`
- `Contribution Record`
- `Contribution Graph`
- `Source Plugin`
- `Promotion`
- `Detach`
- `Recompute`

## 5. Default Product Decisions

### 5.1 Target handling
- Ask up to five clarification rounds when the target is unclear.
- After five unclear rounds, present 2-3 candidate targets, a recommended target, and the reason.
- Prefer user intent match first; if still vague, prefer learning executability.

### 5.2 Source handling
- Support PDF, images, scanned documents, and website links.
- Treat source material as reference material, not absolute truth.
- When source material conflicts with external knowledge, the user makes the final choice.
- Downweight low-quality source material and supplement with external knowledge links.

### 5.3 Knowledge base
- Use a local knowledge base / LLM wiki / Obsidian-style store.
- Keep `Canonical Zone` for confirmed, stable, reusable knowledge.
- Allow target-related tags or views in canonical knowledge, but not target-specific primary content.

### 5.4 Lightweight structuring
- Keep `Draft Zone` as a lightweight intermediate layer.
- Prioritize `Knowledge Point`, `Learning Unit`, and `Conflict Record`.
- Extract rather than fully rewrite whenever possible.

### 5.5 Memory
- Split memory into short-term and long-term.
- Use long-term memory for stable user-specific learning information.
- Use short-term memory for transient session context.

### 5.6 Curriculum
- Use five stages: Foundation, Core, Application, Reinforcement, Review.
- Use a rule-based skeleton with LLM-assisted filling.
- Output curriculum, stages, checkpoint plan, review plan, and adjustment rules.

### 5.7 Checkpoint, remediation, review
- Require coverage, understanding, and application for checkpoint pass.
- Trigger remediation before rollback on checkpoint failure.
- Use a fixed + adaptive hybrid review frequency.
- Follow review with a lightweight review probe.

### 5.8 Target revision
- Treat target revision as separate from checkpoint.
- Support refine, branch, and replace modes.
- Preserve curriculum versions rather than overwriting them.
- Keep old review items at lower priority when the target changes.

### 5.9 Safety and conflicts
- Only high-risk conflicts should force user interruption.
- Low-risk conflicts should default to a recommendation with user override.
- Allow canonical aliases only as non-primary labels.
- Use a three-level content safety taxonomy: low risk, medium risk, high risk.
- Treat medium risk as informational-only with a concise disclaimer when needed.
- Treat high risk as block-or-safe-redirect.

### 5.10 Plan validation, observability, provenance, and memory governance
- Run an automatic alignment check after plan generation.
- Ask the user to confirm or revise if the plan is low-confidence or misaligned.
- Use structured traces, metrics, and sampled evaluation.
- Let evaluation read real runtime event logs and version history, not just static blueprints.
- Preserve source references, transformation paths, and conflict rationales.
- Allow users to view, correct, delete, and isolate long-term memory entries.
- Keep only stable, user-confirmed, or repeatedly validated learning information in long-term memory.
- Do not proactively retain sensitive memory unless explicitly requested by the user.

### 5.11 Baseline, fallback, evaluation, safety, and versioning
- Generate a baseline profile after target clarification and before curriculum planning.
- Give the baseline profile its own stable identity so evaluation and curriculum history can reference a specific diagnostic snapshot.
- Prefer local knowledge base first, then curated materials, then internet search when no source material is provided.
- Treat system evaluation as a separate layer from checkpointing.
- Define a separate content-level domain safety policy for high-risk knowledge domains.
- Retain version history and change rationale for canonical knowledge entries.
- Treat baseline as a diagnostic vector over prerequisite mastery, misconception profile, application readiness, fluency, and self-regulation rather than a single score.

### 5.12 Data lifecycle, portfolio, state, and authorization
- Define clear retention, deletion, export, and migration rules for source material, drafts, canonical knowledge, and memory.
- Support a primary target plus branch targets.
- Define curriculum states: draft, active, paused, completed, abandoned, archived.
- Keep curriculum lifecycle state separate from curriculum version history.
- Let users control whether uploaded material may be retained, transformed, reused, or exported.

### 5.13 Baseline rubric, domain taxonomy, and retention behavior
- Assess baseline with a structured rubric as a separate step.
- Use a layered domain taxonomy.
- Support a primary target plus branch targets.
- Preserve a complete curriculum lifecycle state machine.
- Define clear retention, deletion, export, and migration rules for all data classes.
- Evaluate the whole system with structured traces, metrics, and sampled evaluation.
- Use distinct retention behavior for source material, drafts, canonical knowledge, and memory.
- Keep long-term memory stable and useful only.
- Distinguish low-risk, medium-risk, and high-risk domains.
- Recognize legal, medical, financial, and general learning domains as separate handling cases when needed.
- Evaluate the learning system with layered benchmarks covering target clarification, baseline placement, curriculum quality, checkpoint effectiveness, review retention, memory usefulness, source traceability, and detach / rollback correctness, with safety treated as a separate guardrail.

### 5.14 External source strategy
- Handle external retrieval through a versioned contribution graph.
- Use a source plugin as a detachable retrieval entrypoint.
- Create an immutable contribution record for each external retrieval.
- Keep enough contribution history to support diff, promote, rollback, restore, detach, and recompute without losing provenance.
- Promote externally retrieved material only after strong source confidence or user confirmation.
- Allow source provenance to support detach and recompute later.

### 5.15 Retention matrix and lifecycle boundaries
- Treat retention as a per-data-class contract rather than a single global delete rule.
- Distinguish user-visible / user-auditable content from system-internal runtime data.
- Preserve history for draft, canonical, long-term memory, events, trace, and version history records.
- Allow hard delete only where the contract says the underlying payload can be removed without erasing provenance history.

Default lifecycle contract:

| Data class | User boundary | Default lifecycle | Tombstone scope | Hard delete scope | History rule |
|---|---|---|---|---|---|
| Source material | user-auditable | retain | current record | raw payload only | preserve provenance and derived history |
| Draft | user-visible | retain then archive or migrate | current record | none | preserve draft revisions |
| Canonical | user-visible | retain | current version | none | preserve version history and rationale |
| Short-term memory | system-internal | expire | none | full record | no durable history |
| Long-term memory | user-auditable | retain then supersede or archive | current version | none | preserve versions, corrections, and provenance |
| Events | system-internal | retain then archive | none | none | append-only runtime history |
| Trace | system-internal | retain then archive | none | none | append-only observability history |
| Version history | user-auditable | retain | current version pointer | none | preserve the full line of versions |

### 5.16 Frozen runtime defaults
- Freeze the runtime defaults that affect learning-agent judgment so implementation and tests use one source of truth.
- Keep the defaults stable unless a new product decision changes them explicitly.
- Expose the values as configurable policy inputs where deployment tuning is acceptable, but do not leave them implicit.

| Area | Default | Configurable? | Trigger and fallback |
|---|---|---|---|
| Target clarification rounds | 5 | No | After 5 unclear rounds, present 2-3 candidate targets and recommend one |
| Candidate fallback confidence | 0.66 / 0.55 / 0.44 | No | Used to rank fallback target candidates |
| Conflict confidence threshold | 0.70 | Yes, with this default frozen | Below this, prefer recommendation-first handling |
| Conflict escalation threshold | 0.60 | Yes, with this default frozen | Below this, or on repeated/high-risk conflicts, escalate to the user |
| Review cadence | 1 / 3 / 2 / 7 / 14 days by stage | Yes, with this default frozen | Foundation / Core / Application / Reinforcement / Review |
| Review probe size | 1 prompt | No | Keep review lightweight and do not expand into a full retest |
| Memory decay windows | 24h / 48h / 7d / 90d / none | Yes, with this default frozen | Short-term expires quickly; long-term soft-decays but does not auto-expire |
| Memory promotion validation | 2 validations | No | Promote stable memory only after repeated validation or user confirmation |
| Checkpoint thresholds | 0.80 / 0.75 / 0.70 | Yes, with this default frozen | Coverage, understanding, and application must all pass |
| Checkpoint rollback order | remediation before rollback | No | Retry only after remediation succeeds |

- The default candidate count remains 3.
- High-risk conflicts always escalate.
- Long-term memory does not have a default hard expiration.

### 5.17 Token budget policy
- Freeze token budgets per stage so the implementation can enforce cost limits without guessing.
- Treat source intake, review probe, and evaluation as token-saving steps.
- Treat extraction, summarization, and draft assembly as quality-first steps.
- When a budget is exceeded, stop expanding the step and downgrade to the listed fallback instead of silently increasing the call size.
- Show the downgraded state in the UI so the user can see whether the system produced a partial extraction, compressed summary, lightweight probe, or sampled evaluation.

| Phase | Max tokens | Priority | Trigger and fallback |
|---|---|---|---|
| Source intake | 0 | Token-saving | Metadata-only intake; do not spend model tokens on routing or validation |
| Extraction | 2048 | Quality-first | Chunk-by-chunk extraction; preserve the raw payload and mark the result partial if needed |
| Summarization | 1024 | Quality-first | Compress to bullet points; preserve citations and avoid cross-source synthesis when constrained |
| Draft assembly | 1536 | Quality-first | Emit knowledge-point skeletons; defer canonical rewriting when the budget is tight |
| Review probe | 256 | Token-saving | Ask one short question with immediate feedback and no full retest |
| Evaluation | 768 | Token-saving | Run sampled trace-based evaluation and skip exhaustive benchmark expansion |

- The frozen evaluation pack uses five layers and 13 scenarios: offline rubric evaluation, interactive tutoring evaluation, workflow evaluation, traceability evaluation, and longitudinal learning evaluation.
- The frozen benchmark dimensions are target clarification convergence, baseline placement accuracy, curriculum quality, checkpoint effectiveness, review retention, memory usefulness, source traceability, and detach / rollback correctness.
- Release requires every dimension to meet its floor and the overall score to reach 0.85; source traceability and detach / rollback correctness are hard-fail dimensions.
- Regression is flagged when the overall score drops by 0.05 or more, or when any dimension falls below its floor.

## 6. User Stories

- As a user with a vague goal, I want the agent to help me clarify what I should learn.
- As a user with uploaded material, I want the agent to turn it into reusable learning assets.
- As a user with no material, I want the agent to still build a workable learning plan.
- As a user learning over time, I want the agent to remember my mistakes and weak points.
- As a user whose goal changes, I want the agent to revise the plan without losing history.
- As a user who cares about trust, I want to know where the knowledge came from and whether it can be removed.

## 7. System Outline

### 7.1 Main flow
Source Material -> Raw Zone -> Extraction -> Chunking -> Signal Extraction -> Draft Zone -> Conflict/Confidence Check -> Canonical Zone -> Curriculum Orchestration -> Checkpoint / Review / Remediation -> Memory Updates

### 7.2 Core modules
- Target Clarifier
- Source Intake
- Text Extraction and Normalization
- Chunking and Indexing
- Signal Extraction
- Knowledge Point Assembly
- Learning Unit Assembly
- Conflict and Confidence Check
- Draft Zone Write
- Canonical Promotion
- Memory Update
- Curriculum Orchestrator
- Checkpoint
- Review
- Remediation
- Target Revision Handler
- Source Plugin
- Contribution Graph

## 8. Evaluation Plan

- Measure whether plans align with target.
- Measure whether checkpoints detect mastery correctly.
- Measure whether review probes retain signal.
- Measure whether source contributions can be traced and detached.
- Measure whether long-term memory improves future planning without pollution.
- Measure whether the frozen benchmark pack and release gate remain stable under regression runs.

## 9. Security and Safety

- Use content-level safety policy for sensitive domains.
- Escalate high-risk conflicts to the user.
- Keep authorization scope explicit for uploaded and derived content.
- Preserve user control over retention, reuse, deletion, and export.

## 10. Open Questions

- Exact node breakdown
- Exact storage format
- Obsidian folder and file organization
- Numeric thresholds and timing values
- Canonical entry version diff format
- Exact state transition rules for curriculum state machine
- Exact source plugin interface
- Exact detach / rollback mechanics for external sources

## 11. Prototype Verdict

The throwaway interaction prototype suggests the following defaults are stable enough to keep:

- Target clarification should use one concrete question at a time, then narrow with context-specific follow-ups.
- After repeated ambiguity, candidate targets plus one recommendation are easier to understand than more open-ended probing.
- Baseline should read as a diagnostic vector, not a score.
- Review probes should stay lightweight: question, short answer, immediate feedback, next step.
- No-source fallback should be explicit and fixed in order: local knowledge base -> curated materials -> internet search.
- Target revision should always force an explicit mode choice: refine, branch, or replace.
- A single-screen layout with conversation, visible state, and a timeline is easier to inspect than a wizard-style flow.

Shapes that looked unstable in the prototype:

- Multi-part onboarding prompts that ask for target, constraints, and source context at once.
- Baseline questions that try to compress all dimensions into one subjective score.
- Review probes that drift into a full retest.
- Target revision prompts that do not state what happens to the old curriculum version.

This PRD still intentionally keeps implementation details out of scope until the architecture is stable enough to break into issues.

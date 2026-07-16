# Learning Agent Design Draft

Status: Draft

## 0. How to read this document

- `Confirmed` means the decision is already settled and should not be reopened unless a new constraint appears.
- `Default Recommendation` means the decision is not fully forced, but this draft should use the recommended option unless we later discover a reason to change it.
- `To Confirm` means the point still matters for implementation or product behavior, but we have not yet locked it down.

## 1. Background and Goal

### Problem
Build a production-grade learning agent that helps a user clarify a learning target, ingest source material, structure knowledge, teach progressively, quiz periodically, revise the plan when the target changes, and retain durable learning memory.

### Goals
- Help users clarify vague learning intent into an actionable target.
- Convert uploaded or external source material into a local reusable knowledge base.
- Minimize token usage through lightweight structuring.
- Support long-term learning through checkpointing, remediation, and review.
- Preserve learning history when the target changes.

### Non-goals
- This is not a single-turn Q&A bot.
- This is not a full course marketplace.
- This is not a multi-user platform in the first version.

## 2. Confirmed Domain Definitions

### Confirmed
- `Target`: the user's intended learning goal.
- `Source Material`: user-uploaded or externally gathered learning/reference material.
- `Raw Zone`: minimal-processing storage for original source material.
- `Draft Zone`: lightweight structured intermediate storage.
- `Canonical Zone`: confirmed, stable, reusable knowledge storage.
- `Knowledge Point`: a small self-contained learning fact.
- `Learning Unit`: a compact course-ready group of knowledge points.
- `Conflict Record`: a record of disagreement between sources, recommendations, and user choice.
- `Short-term Memory`: transient context for the current session.
- `Long-term Memory`: stable user-specific learning information.
- `Curriculum Orchestrator`: the module that turns target, canonical knowledge, and memory into a staged plan.
- `Stage`: a learning phase in the curriculum.
- `Stage Plan`: the mapping from a stage to learning units, checkpoint timing, and completion criteria.
- `Target Revision`: a change to the learning target during an active learning process.
- `Curriculum Version`: a retained version of a curriculum after target revision.
- `Checkpoint`: a verification point for learning progress.
- `Review`: revisiting prior knowledge based on mistakes, weak points, schedule, or forgetting risk.
- `Remediation`: additional learning work after failure or weakness.
- `Review Probe`: a lightweight post-review check.

### Explanation
These definitions exist to keep the knowledge model stable. The same words should not be reused to mean different things in implementation.

## 3. Final Decisions

### 3.1 Target clarification
- Confirmed: if the target is unclear, the agent may ask up to five clarification rounds.
- Confirmed: if still unclear after five rounds, the agent should present 2-3 candidate targets, a recommended target, and the reason for the recommendation.
- Default: prioritize user intent match first; if intent is still vague, prioritize learning executability.

### 3.2 Source material handling
- Confirmed: supported input formats include PDF, images, scanned documents, and website links.
- Confirmed: source material is reference material, not an absolute source of truth.
- Confirmed: when source material conflicts with external knowledge, the user makes the final choice.
- Confirmed: low-quality source material should be downweighted and supplemented with external knowledge links.

### 3.3 Local knowledge base
- Confirmed: use a local knowledge base / LLM wiki / Obsidian-style store.
- Confirmed: the knowledge base exists to minimize token usage and persist learning assets locally.
- Confirmed: `Canonical Zone` may keep target-related tags or views, but target-specific content must not be written as primary content.

### 3.4 Lightweight structuring
- Confirmed: `Draft Zone` is a lightweight intermediate layer, not a full course layer.
- Confirmed: `Draft Zone` should prioritize `Knowledge Point`, `Learning Unit`, and `Conflict Record`.
- Default: `Knowledge Point` and `Learning Unit` should be extracted rather than fully rewritten.

### 3.5 Memory
- Confirmed: memory is split into short-term and long-term.
- Confirmed: long-term memory stores stable user-specific learning information such as mistakes, weak points, preferences, and durable behavior patterns.
- Confirmed: short-term memory stores transient session context.

### 3.6 Curriculum and stages
- Confirmed: the default curriculum has five stages.
- Confirmed stage order:
  - Foundation
  - Core
  - Application
  - Reinforcement
  - Review
- Confirmed: `Curriculum Orchestrator` uses rule-based skeletons with LLM-assisted filling.
- Confirmed: `Curriculum Orchestrator` outputs:
  - curriculum
  - stages
  - checkpoint plan
  - review plan
  - adjustment rules

### 3.7 Checkpoint, remediation, review
- Confirmed: checkpoint passing requires coverage, understanding, and application.
- Confirmed: checkpoint failure first triggers remediation rather than immediate stage rollback.
- Confirmed: remediation may create a separate learning unit, but not always.
- Confirmed: review uses a fixed + adaptive hybrid frequency policy.
- Confirmed: review is followed by a lightweight review probe.
- Confirmed: review probe is intentionally lightweight and not a full retest.

### 3.8 Target revision
- Confirmed: target revision is a separate mechanism from checkpoint.
- Confirmed modes:
  - refine
  - branch
  - replace
- Confirmed: old curriculum versions are preserved rather than overwritten.
- Confirmed: new target takes priority, while old review items may be retained with lower priority.

### 3.9 Safety and conflicts
- Confirmed: only high-risk conflicts should force user interruption.
- Confirmed: low-risk conflicts should default to a recommendation, while allowing user override.
- Confirmed: canonical aliases are allowed only as non-primary labels.
- Default: use a three-level content safety taxonomy: low risk, medium risk, high risk.
- Default: treat medium risk as informational-only with a concise disclaimer when needed.
- Default: treat high risk as block-or-safe-redirect.

### 3.10 Plan validation, observability, provenance, and memory governance
- Default: after the curriculum orchestrator produces a plan, run an automatic alignment check against the target before execution.
- Default: if the plan is low-confidence or misaligned, ask the user to confirm or revise before proceeding.
- Default: use structured traces, metrics, and sampled evaluation rather than minimal logs or full exhaustive recording.
- Default: evaluation should be able to consume real runtime event logs and version history, not only static shape checks.
- Default: preserve source references, transformation paths, and conflict rationales for knowledge points and learning units.
- Default: allow users to view, correct, delete, and isolate long-term memory entries.
- Default: keep only stable, user-confirmed, or repeatedly validated learning information in long-term memory.
- Default: do not proactively retain sensitive memory unless explicitly requested by the user.

### 3.11 Baseline profile, no-source fallback, system evaluation, domain safety, and knowledge versioning
- Default: generate a baseline profile as a separate step after target clarification and before curriculum planning.
- Default: give the baseline profile its own stable identifier so curriculum versions and evaluation traces can refer to the same diagnostic snapshot.
- Default: when no source material is provided, prefer the local knowledge base first, then preloaded教材/curated materials, then internet search.
- Default: treat system evaluation as a separate layer from checkpointing, using structured traces, metrics, and sampled evaluation.
- Default: define a separate content-level domain safety policy for high-risk knowledge domains.
- Default: retain version history and change rationale for canonical knowledge entries.
- Default: treat baseline as a diagnostic vector over prerequisite mastery, misconception profile, application readiness, fluency, and self-regulation rather than a single score.

### 3.12 Data lifecycle, target portfolio, curriculum state, and authorization scope
- Default: define clear retention, deletion, export, and migration rules for source material, drafts, canonical knowledge, and memory.
- Default: allow a target portfolio with a primary target and branch targets managed in parallel.
- Default: define a curriculum state machine with draft, active, paused, completed, abandoned, and archived states.
- Default: keep curriculum lifecycle state separate from curriculum version history.
- Default: let users control whether uploaded material may be retained, transformed, reused, or exported.

### 3.13 Baseline rubric, domain taxonomy, knowledge versioning, system evaluation, and safety
- Default: assess baseline with a structured rubric as a separate step after target clarification.
- Default: use a layered domain taxonomy instead of a single high-risk/low-risk label or per-target bespoke policy.
- Default: allow users to control whether uploaded material may be retained, transformed, reused, or exported.
- Default: support a primary target plus branch targets in the target portfolio.
- Default: preserve a complete curriculum lifecycle state machine.
- Default: define clear retention, deletion, export, and migration rules for all data classes.
- Default: evaluate the whole system with structured traces, metrics, and sampled evaluation.
- Default: evaluate the system with layered benchmarks covering target clarification, baseline placement, curriculum quality, checkpoint effectiveness, review retention, memory usefulness, source traceability, and detach / rollback correctness, with safety treated as a separate guardrail.

### 3.14 Retention policy boundaries and domain taxonomy minimum labels
- Default: source material, drafts, canonical knowledge, and short-term memory should have distinct retention behavior.
- Default: long-term memory should retain only stable and useful learning information, not transient session noise.
- Default: the minimum domain taxonomy should distinguish low-risk, medium-risk, and high-risk domains.
- Default: the taxonomy should at least recognize legal, medical, financial, and general learning domains as separate handling cases when needed.

### 3.15 External source strategy and source plugins
- Default: external retrieval should be handled through a versioned contribution graph, with a source plugin acting as the detachable retrieval entrypoint.
- Default: each external retrieval should create an immutable contribution record with source, version, confidence, authorization, and transformation lineage.
- Default: contribution history should be rich enough to support diff, promote, rollback, restore, detach, and recompute without losing provenance.
- Default: externally retrieved material may enter Raw or Draft, but it should only become Canonical after either strong source confidence or user confirmation.
- Default: source provenance should preserve enough information to detach a source contribution and recompute affected derived knowledge later.

### 3.16 Retention matrix and lifecycle boundaries
- Confirmed: retention should be defined per data class, not as one blanket delete rule.
- Confirmed: user-visible and user-auditable data must be separated from system-internal runtime data.
- Confirmed: draft, canonical, long-term memory, events, trace, and version history keep history rather than disappearing silently.
- Default: hard delete is reserved for data that can be removed without erasing required provenance.

| Data class | Boundary | Default lifecycle | Tombstone scope | Hard delete scope | History rule |
|---|---|---|---|---|---|
| Source material | user-auditable | retain | current record | raw payload only | keep provenance and derived history |
| Draft | user-visible | retain then archive or migrate | current record | none | keep draft revisions |
| Canonical | user-visible | retain | current version | none | keep version history and rationale |
| Short-term memory | system-internal | expire | none | full record | no durable history |
| Long-term memory | user-auditable | retain then supersede or archive | current version | none | keep versions, corrections, and provenance |
| Events | system-internal | retain then archive | none | none | append-only runtime history |
| Trace | system-internal | retain then archive | none | none | append-only observability history |
| Version history | user-auditable | retain | current version pointer | none | keep the full line of versions |

### 3.17 Frozen runtime defaults
- Confirmed: the runtime defaults that influence judgment are frozen so implementation and tests share one source of truth.
- Default: keep the defaults stable unless a new product decision changes them explicitly.
- Default: allow deployment tuning only where the policy is explicitly marked configurable.

| Area | Default | Configurable? | Trigger and fallback |
|---|---|---|---|
| Target clarification rounds | 5 | No | After 5 unclear rounds, fall back to 2-3 candidates and recommend one |
| Candidate fallback confidence | 0.66 / 0.55 / 0.44 | No | Rank fallback candidates from most to least executable |
| Conflict confidence threshold | 0.70 | Yes | Below this, handle the conflict recommendation-first |
| Conflict escalation threshold | 0.60 | Yes | Below this, or on repeated/high-risk conflicts, escalate to the user |
| Review cadence | 1 / 3 / 2 / 7 / 14 days by stage | Yes | Foundation / Core / Application / Reinforcement / Review |
| Review probe size | 1 prompt, immediate feedback, no full retest | No | Keep review lightweight |
| Memory decay windows | 24h / 48h / 7d / 90d / none | Yes | Short-term expires quickly; long-term soft-decays without auto-expiry |
| Memory promotion validation | 2 validations | No | Promote only after repeated validation or user confirmation |
| Checkpoint thresholds | 0.80 / 0.75 / 0.70 | Yes | Coverage, understanding, and application must all pass |
| Checkpoint rollback order | remediation before rollback | No | Retry only after remediation succeeds |

- `No` means a stable constant in product behavior.
- `Yes` means a tunable default, but the value above is the frozen baseline for this repo.
- Long-term memory has no default hard expiration.

### 3.18 Token budget policy
- Confirmed: token budgets are frozen per phase so later implementation and tests can enforce cost ceilings consistently.
- Confirmed: source intake, review probe, and evaluation prioritize token savings.
- Confirmed: extraction, summarization, and draft assembly prioritize content quality.
- Default: when a budget is exhausted, the system should downgrade to the listed fallback instead of expanding the call.
- Default: the UI should surface the downgraded state so the user can see whether the system produced a partial extraction, compressed summary, lightweight probe, or sampled evaluation.

| Area | Default | Configurable? | Trigger and fallback |
|---|---|---|---|
| Source intake | 0 tokens | No | Metadata-only intake; do not spend model tokens on routing or validation |
| Extraction | 2048 tokens | Yes, with this default frozen | Chunk-by-chunk extraction; preserve raw payload and mark the result partial if needed |
| Summarization | 1024 tokens | Yes, with this default frozen | Compress to bullet points; preserve citations and avoid cross-source synthesis when constrained |
| Draft assembly | 1536 tokens | Yes, with this default frozen | Emit knowledge-point skeletons; defer canonical rewriting when the budget is tight |
| Review probe | 256 tokens | No | Ask one short question with immediate feedback and no full retest |
| Evaluation | 768 tokens | Yes, with this default frozen | Run sampled trace-based evaluation and skip exhaustive benchmark expansion |

- The frozen evaluation pack uses five layers and 13 scenarios.
- The frozen benchmark dimensions are target clarification convergence, baseline placement accuracy, curriculum quality, checkpoint effectiveness, review retention, memory usefulness, source traceability, and detach / rollback correctness.
- Release requires every dimension to meet its floor and the overall score to reach 0.85.
- Source traceability and detach / rollback correctness are hard-fail dimensions.
- Regression is flagged when the overall score drops by 0.05 or more, or when any dimension falls below its floor.

## 4. Default Recommendation Table

| Area | Recommended Default | Why |
|---|---|---|
| Curriculum orchestrator | Rule skeleton + LLM fill | Stable, explainable, low token cost |
| Review frequency | Fixed + adaptive hybrid | Balanced, robust, and personalized |
| Target revision trigger | Strong-signal only | Avoids noisy curriculum churn |
| Conflict escalation | High-risk only | Preserves flow while protecting safety |
| Remediation reuse | Merge similar failures | Reduces duplication and token cost |
| Review probe difficulty | Mostly low difficulty | Keeps review lightweight |
| Canonical alias | Allowed, non-primary only | Improves retrieval without polluting canonical content |
| Learning unit merge | Merge on overlapping topic/dependency/goal | Prevents curriculum bloat |
| Stage plan fields | Minimal fields only | Keeps stage execution clear without overfitting the schema |
| Plan validation | Automatic alignment check, then user confirmation on low confidence | Prevents plans from drifting away from the target |
| Observability | Structured traces, metrics, sampled evaluation | Supports debugging and iteration without over-logging |
| Token budgets | Source intake, review probe, and evaluation save tokens first; extraction, summarization, and draft assembly protect quality first | Keeps the cheapest stages cheap while protecting knowledge fidelity |
| Provenance | Preserve references, transformation paths, and conflict rationales | Makes the knowledge base auditable |
| Memory governance | User can view, correct, delete, and isolate long-term memory | Prevents memory pollution and preserves trust |
| Baseline profile | Separate step after target clarification | Prevents the plan from starting at the wrong level |
| No-source fallback | Local KB -> curated materials -> internet search | Preserves utility while controlling cost and risk |
| System evaluation | Separate layer from checkpointing | Measures whether the whole agent is converging |
| Domain safety | Separate content-level policy for high-risk domains | Keeps generated content safe, not just conflict handling |
| Knowledge versioning | Keep history and rationale for canonical entries | Preserves traceability and knowledge evolution |
| Data lifecycle | Define retention, deletion, export, and migration rules | Makes storage, deletion, and portability explicit |
| Target portfolio | Primary target plus branch targets | Supports multi-direction learning without losing continuity |
| Curriculum state | active / paused / completed / abandoned / archived | Clarifies plan lifecycle and recovery behavior |
| Authorization scope | User controls retention, transformation, reuse, export | Preserves trust and clarifies rights |
| Baseline rubric | Structured rubric after target clarification | Prevents curriculum from starting at the wrong level |
| Domain taxonomy | Layered risk taxonomy | Enables consistent content handling across domains |
| System evaluation | Structured traces, metrics, sampled evaluation | Measures agent convergence across sessions |
| Retention policy | Distinct behavior per data class | Keeps storage rules aligned with data purpose |
| Domain taxonomy minimum labels | Low / medium / high risk plus domain-specific handling when needed | Gives a stable floor for safety handling |
| External source strategy | Versioned contribution graph with detachable source plugins | Lets external knowledge be added, tracked, and safely removed |

## 5. Architecture Outline

### 5.1 High-level flow
Source Material -> Raw Zone -> Extraction -> Chunking -> Signal Extraction -> Draft Zone -> Conflict/Confidence Check -> Canonical Zone -> Curriculum Orchestration -> Checkpoint/Review/Remediation -> Memory Updates

### 5.2 Core modules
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

## 6. What is already settled vs. what is still open

### Settled
- Target clarification rules
- Source format support
- Raw/Draft/Canonical zones
- Lightweight Draft Zone
- Memory split
- Five-stage curriculum
- Target revision modes
- Checkpoint, remediation, review probe
- Safety and conflict rules

### Default recommendation
- Orchestrator should be rule-first, LLM-assisted
- Review should be hybrid frequency
- Review probes should be lightweight
- Remediation should be reusable, but not always separate

### Still open
- Exact node breakdown
- Exact storage format
- Obsidian folder and file organization
- Numeric thresholds and timing values
- Canonical entry version diff format
- Exact state transition rules for curriculum state machine
- Exact source plugin interface
- Exact detach / rollback mechanics for external sources

## 7. Notes on explanation level

This draft should include short decision-level explanations for each confirmed section.

- Enough explanation: why the decision exists, what it protects, and what it implies.
- Too much explanation: implementation details, prompt text, field types, or UI wireframes.

The goal is to keep this document useful for design and later PRD conversion without turning it into implementation notes.

## 8. Prototype Findings

The throwaway prototype did not validate production logic, but it did make a few interaction preferences clearer:

- Stable prompt shapes:
  - one-question target clarification
  - candidate recommendation after repeated ambiguity
  - baseline as a short diagnostic vector
  - lightweight review probe with immediate feedback
  - explicit target revision mode choice
- Stable UI pattern:
  - a single screen with conversation, state inspector, and timeline beats a multi-step wizard
  - visible state helps more than hidden transitions for this product
- Unstable prompt shapes:
  - multi-part onboarding prompts
  - single-score baseline prompts
  - review probes that become full tests
  - target change prompts that do not say what happens to the old curriculum
- No-source fallback order:
  - local knowledge base
  - curated materials
  - internet search

These findings should be treated as interaction defaults unless a later user test contradicts them.

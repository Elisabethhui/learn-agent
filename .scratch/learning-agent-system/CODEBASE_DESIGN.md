# Learning Agent Codebase Design

Status: Draft

This document turns the PRD and design draft into a codebase-level design using the `codebase-design` vocabulary:
`module`, `interface`, `implementation`, `seam`, `adapter`, `depth`, `leverage`, and `locality`.

It is intentionally not production code. Its job is to define the shape of the system so the implementation can be split into small, agent-friendly slices later.

## 1. Architecture Summary

### 1.1 Design goals

- Keep the core learning workflow deep: small interface, lots of behavior behind it.
- Keep storage human-readable where users may inspect or edit content.
- Keep runtime state and provenance explicit and replayable.
- Keep external source integration detachable so it can be removed or recomputed without corrupting the knowledge base.

### 1.2 Layered architecture

```mermaid
flowchart TB
  U[User / Uploaded Material / External Links] --> A[Adapters]
  A --> I[Intake and Normalization]
  I --> D[Draft Knowledge]
  D --> C[Canonical Knowledge]
  C --> O[Curriculum Orchestrator]
  O --> E[Checkpoint / Review / Remediation]
  E --> M[Memory and Provenance Updates]
  A --> S[Source Plugins]
  S --> G[Contribution Graph]
  G --> D
  G --> C
  O --> T[Target Revision Handler]
  T --> O
```

### 1.3 Core modules

| Module | Interface responsibility | Implementation responsibility | Forbidden responsibility |
|---|---|---|---|
| Target Clarifier | Clarify vague target into a stable target record | Multi-turn dialogue, candidate generation, recommendation ranking | Planning curriculum before target is stable |
| Source Intake | Accept source material and route it to raw storage | File/link normalization, validation, attachment | Deciding canonical truth |
| Extraction and Normalization | Produce normalized text and structure | OCR, text extraction, chunking, format-specific cleanup | Curriculum planning |
| Draft Assembly | Turn source signals into lightweight knowledge candidates | Knowledge point assembly, learning unit assembly, conflict detection | Full course authoring |
| Canonical Promotion | Promote stable knowledge into canonical storage | Deduplication, aliasing, versioning, provenance binding | Rewriting target-specific primary content in canonical store |
| Runtime Policy | Expose frozen thresholds and timing defaults | Confidence thresholds, conflict escalation, review cadence, memory decay, checkpoint thresholds | Hiding runtime judgment values in scattered literals |
| Curriculum Orchestrator | Produce stage plans and checkpoint/review plans | Stage sequencing, checkpoint timing, remediation logic | Source extraction |
| Memory Update | Decide what becomes short-term or long-term memory | Memory selection, retention, decay, isolation | Acting as canonical knowledge base |
| Target Revision Handler | Reconcile target changes with active curriculum | refine/branch/replace handling, version retention | Mutating old versions in place |
| Source Plugin Host | Talk to detachable source providers | plugin capability checks, attach/refresh/detach orchestration | Owning canonical truth |
| Contribution Graph | Track versioned source lineage | immutable contribution records, recompute triggers | Curriculum generation directly |

## 2. Exact Node Breakdown

### 2.1 Core domain model

These are the stable business objects.

#### Target

- `target_id`
- `learner_id`
- `query_text`
- `normalized_goal`
- `status` (`clarifying`, `stable`, `revising`, `retired`)
- `confidence`
- `created_at`
- `updated_at`
- `source` (`user`, `derived`)

Ownership:
- Owned by the learner.

Lifecycle:
- Created during clarification.
- May be revised, branched, replaced, or retired.

#### BaselineProfile

- `baseline_id`
- `target_id`
- `learner_id`
- `skill_state`
- `knowledge_gaps`
- `strengths`
- `constraints`
- `assessment_rubric`
- `created_at`

Lifecycle:
- Created after target clarification and before curriculum generation.

#### LearnerProfile

- `learner_id`
- `preferences`
- `mistake_patterns`
- `weak_points`
- `review_behavior`
- `retention_preferences`
- `safety_preferences`
- `updated_at`

Lifecycle:
- Persistent across sessions.
- Updated only from validated memory updates.

#### KnowledgePoint

- `knowledge_point_id`
- `canonical_entry_id`
- `title`
- `statement`
- `type` (`definition`, `rule`, `concept`, `example`, `mistake`, `warning`)
- `source_refs`
- `confidence`
- `tags`
- `version`
- `status` (`draft`, `canonical`, `deprecated`)

#### LearningUnit

- `learning_unit_id`
- `title`
- `objective`
- `knowledge_point_ids`
- `prerequisites`
- `completion_criteria`
- `review_policy`
- `remediation_policy`
- `version`
- `status`

#### ConflictRecord

- `conflict_id`
- `subject_id`
- `conflict_type`
- `source_claims`
- `external_claims`
- `recommended_choice`
- `user_choice`
- `resolution_status`
- `rationale`
- `created_at`

#### Curriculum

- `curriculum_id`
- `target_id`
- `baseline_id`
- `stage_ids`
- `status`
- `version`
- `revision_parent_id`
- `created_at`
- `updated_at`

#### Stage

- `stage_id`
- `curriculum_id`
- `name` (`Foundation`, `Core`, `Application`, `Reinforcement`, `Review`)
- `objective`
- `order`
- `learning_unit_ids`
- `checkpoint_ids`
- `status`

#### Checkpoint

- `checkpoint_id`
- `curriculum_id`
- `stage_id`
- `learning_unit_ids`
- `pass_criteria`
- `pass_thresholds`
- `probe_plan`
- `remediation_plan`
- `status`

#### ReviewProbe

- `review_probe_id`
- `checkpoint_id`
- `knowledge_point_ids`
- `difficulty`
- `expected_signal`
- `result`
- `created_at`
- `cadence_days`

#### Remediation

- `remediation_id`
- `checkpoint_id`
- `trigger_reason`
- `learning_unit_ids`
- `retry_policy`
- `created_at`
- `status`

#### RuntimePolicy

- `clarification`
- `baseline`
- `conflict`
- `review`
- `memory`
- `checkpoint`

This snapshot owns the frozen defaults for runtime judgment so the rest of the system can treat them as a single source of truth.

### 2.2 External source model

These objects are not canonical knowledge. They exist to preserve provenance and support detach/recompute.

#### SourceMaterial

- `source_material_id`
- `source_type` (`pdf`, `image`, `scan`, `url`)
- `origin_uri`
- `content_hash`
- `raw_location`
- `authorization_scope`
- `ingest_status`

#### ContributionRecord

- `contribution_id`
- `source_material_id`
- `plugin_id`
- `plugin_version`
- `version`
- `retrieved_at`
- `confidence`
- `transformation_lineage`
- `derived_entry_ids`
- `detach_state`

#### ContributionGraphNode

- `node_id`
- `contribution_id`
- `parent_ids`
- `child_ids`
- `status`
- `recompute_flag`
- `history`

#### SourcePluginManifest

- `plugin_id`
- `name`
- `version`
- `capabilities`
- `supported_source_types`
- `compatibility`

### 2.3 Runtime state

These objects are derived during execution and may be persisted for replay/debugging.

- `StateEvent`
- `ExecutionTrace`
- `TraceReplaySnapshot`
- `ContributionDiff`
- `AlignmentCheckResult`
- `ConfidenceScore`
- `CheckpointThresholds`
- `ReviewCadence`
- `RuntimePolicySnapshot`
- `ReviewSchedule`
- `MemoryUpdateDecision`
- `RetrievalResult`
- `CurriculumLifecycleTransition`

### 2.4 Ownership and lifecycle rules

- Core domain model is owned by product logic and may be versioned.
- External source model is owned by provenance and adapter logic.
- Runtime state is owned by orchestration and observability.
- Nothing in runtime state may become canonical without an explicit promotion step.

## 3. Exact Storage Format

### 3.1 Storage boundary choices

| Layer | Format | Purpose | Source of truth |
|---|---|---|---|
| Human-readable durable content | Markdown + YAML frontmatter | targets, knowledge points, learning units, curricula, conflict records | yes |
| Runtime event log | JSONL | state transitions, contribution events, review events, memory decisions | yes for runtime, no for content |
| Search/index cache | SQLite | fast retrieval, dedupe, lookup, ranking | no, derived |
| Raw source payloads | original files | immutable provenance | yes |

### 3.2 Markdown contract

Markdown files are the primary durable, inspectable storage for user-facing knowledge objects.

Common frontmatter fields:

- `id`
- `type`
- `version`
- `status`
- `created_at`
- `updated_at`
- `source_refs`
- `parent_id`
- `tags`
- `confidence`

Rules:

- IDs are stable, opaque strings.
- Timestamps use RFC 3339 UTC.
- Source references use stable IDs, not filesystem paths.
- Markdown body stores the human-readable explanation and no runtime-only trace data.

### 3.3 YAML frontmatter vs body

- Frontmatter stores identity, linkage, versioning, and state.
- Body stores the content a learner or maintainer can read.
- If a field is needed for routing, retrieval, or provenance, it belongs in frontmatter or a sidecar record, not in prose.

### 3.4 JSON / JSONL contract

Use JSON for:

- plugin manifests
- state events
- contribution graph records
- diff payloads
- execution traces

Use JSONL for append-only logs.

### 3.5 SQLite contract

SQLite is an implementation detail for:

- indexing
- search
- deduplication
- fast reverse lookup of source refs and versions

It must be derivable from the markdown + JSONL sources and may be rebuilt.

## 4. Obsidian Folder and File Organization

### 4.1 Vault layout

```text
vault/
  00-inbox/
    source-material/
    candidate-imports/
  01-targets/
    active/
    archived/
  02-baseline/
  03-draft/
    knowledge-points/
    learning-units/
    conflict-records/
  04-canonical/
    knowledge-points/
    learning-units/
    aliases/
  05-curriculum/
    active/
    paused/
    completed/
    abandoned/
    archived/
  06-memory/
    short-term/
    long-term/
  07-sources/
    raw/
    normalized/
    external/
  08-contribution-graph/
  09-events/
  10-index/
  99-archive/
  99-trash/
```

### 4.2 File naming rules

- Use opaque IDs in filenames.
- Pattern: `<type>-<id>.md`
- Avoid semantic names as the primary filename because targets and knowledge evolve.
- Human-readable titles live in frontmatter and body headings.

### 4.3 Read/write permissions

Program may write:

- `00-inbox/`
- `01-targets/active/`
- `02-baseline/`
- `03-draft/`
- `04-canonical/`
- `05-curriculum/`
- `06-memory/`
- `07-sources/`
- `08-contribution-graph/`
- `09-events/`
- `10-index/`

Program may move content to:

- `99-archive/`
- `99-trash/`

### 4.4 Generated vs user-editable regions

- User-editable: target notes, source notes, canonical knowledge prose, explicit conflicts, curriculum notes.
- Auto-generated: draft extraction, index files, event logs, contribution graph materialization, cache files.

### 4.5 Seam and adapter placement

- The Obsidian vault is the external seam for durable content.
- File system and markdown parsing are adapter responsibilities.
- Core planning logic must not depend on Obsidian-specific details beyond the file contract.

## 5. Exact State Transition Rules for Curriculum State Machine

### 5.1 States

- `draft`
- `active`
- `paused`
- `completed`
- `abandoned`
- `archived`

### 5.2 Allowed transitions

| From | To | Trigger |
|---|---|---|
| draft | active | curriculum approved |
| active | paused | user pause or temporary stop |
| paused | active | resume |
| active | completed | all stages satisfied |
| active | abandoned | user stops or target replaced without merge |
| paused | abandoned | user abandons paused plan |
| completed | archived | retention / housekeeping |
| abandoned | archived | retention / housekeeping |

### 5.3 Transition contract

Each transition must record:

- trigger event
- preconditions
- guard conditions
- side effects
- failure mode
- event record

Rules:

- No transition may destroy prior curriculum versions.
- A target revision creates a new curriculum version instead of mutating the prior one.
- Checkpoint failure does not directly transition curriculum state; it routes to remediation first.

### 5.4 Interface boundary

The state machine interface exposes:

- `transition(curriculum_id, event) -> result`
- `current_state(curriculum_id) -> state`
- `history(curriculum_id) -> event_list`

Internal implementation may contain:

- retry logic
- guard evaluation
- invariant repair
- persistence batching

## 6. Exact Source Plugin Interface

### 6.1 Plugin interface

The plugin seam is the only place external source providers may enter the system.

Required capabilities:

- `detect`
- `fetch`
- `normalize`
- `attach`
- `refresh`
- `detach`
- `report_error`

### 6.2 Contract

#### detect

Input:
- source hint, URL, file metadata, or user upload metadata

Output:
- supported / unsupported
- detected source type
- confidence

#### fetch

Input:
- plugin context
- source handle

Output:
- raw payload
- retrieval metadata

#### normalize

Input:
- raw payload

Output:
- normalized text
- structural cues
- extracted metadata

#### attach

Input:
- normalized source
- authorization scope

Output:
- contribution record
- raw location
- attachment status

#### refresh

Input:
- attached source handle

Output:
- updated contribution record
- change summary

#### detach

Input:
- contribution id or source handle

Output:
- detach result
- affected derived entries
- recompute hints

### 6.3 Error classes

- unsupported-source
- fetch-failed
- normalize-failed
- permission-denied
- stale-version
- detach-conflict
- recompute-required

### 6.4 Version compatibility

- Plugin major version must match host major version.
- Minor version mismatches are allowed only if capability negotiation succeeds.
- A plugin must declare supported source types explicitly.

### 6.5 Seam and adapter split

- Plugin host is the seam.
- Each plugin implementation is an adapter.
- Core logic may observe plugin output, but must not depend on plugin internals.

## 7. Exact Detach / Rollback Mechanics for External Sources

### 7.1 Semantics

| Operation | Meaning | Retains derived knowledge? |
|---|---|---|
| `detach` | Remove source contribution from active lineage | yes, until recompute decides otherwise |
| `disable` | Prevent future refresh or fetch | yes |
| `rollback` | Revert a derived entry to a previous version | yes, via version history |
| `purge` | Hard-delete source payload when allowed | not necessarily |
| `restore` | Re-enable a detached or archived source | yes |

### 7.2 Rules

- Detach must not silently delete canonical entries.
- Derived entries keep provenance even when the source is detached.
- If a source update invalidates derived entries, recompute them before purge.
- User-modified canonical content requires protection; automated recompute must not overwrite user edits without an explicit conflict record.

### 7.3 Reference counting and provenance

Each derived object tracks:

- direct source refs
- indirect source refs
- user override flag
- recompute required flag

Rollback chooses the nearest prior version whose provenance is still valid.

## 8. Canonical Entry Version Diff Format

### 8.1 Versioning rules

- Each canonical entry has a monotonic version number.
- Every update records `base_version`.
- Branches create a new version line, not an in-place rewrite.

### 8.2 Diff schema

```json
{
  "entry_id": "kp_001",
  "base_version": "3",
  "new_version": "4",
  "change_type": "field|body|source|dependency|status|rollback|merge",
  "field_changes": [
    {"field": "title", "from": "X", "to": "Y"}
  ],
  "body_changes": {
    "summary": "short human-readable summary",
    "patch": "unified diff or structured replacement"
  },
  "source_changes": [
    {"action": "add", "source_ref": "src_123"}
  ],
  "dependency_changes": [
    {"action": "add", "entry_id": "kp_010"}
  ],
  "status_change": {
    "from": "draft",
    "to": "canonical"
  },
  "conflict_info": {
    "has_conflict": true,
    "conflict_id": "cf_001",
    "resolution": "user_choice"
  },
  "rollback_target": null,
  "created_at": "2026-07-14T00:00:00Z"
}
```

### 8.3 Diff usage

- Drives testing and replay.
- Supports audit and rollback.
- Serves as the bridge between runtime events and durable content history.

## 9. Dependency Map Between the Seven Design Areas

| Area | Depends on |
|---|---|
| Node breakdown | storage format, vault organization, source plugin model |
| Storage format | node breakdown, diff format, detach / rollback |
| Vault organization | storage format, node breakdown |
| Curriculum state machine | node breakdown, storage format, diff format |
| Source plugin interface | contribution graph, storage format, detach / rollback |
| Detach / rollback mechanics | source plugin interface, diff format, storage format |
| Canonical entry diff format | storage format, curriculum state machine, detach / rollback |

## 10. Token Budget Policy

- Confirmed: token budgets are frozen per phase so implementation can enforce cost ceilings consistently.
- Confirmed: source intake, review probe, and evaluation are token-saving steps.
- Confirmed: extraction, summarization, and draft assembly are quality-first steps.
- Default: when a budget is exhausted, downgrade to the listed fallback instead of silently increasing the call size.
- Default: UI should surface the downgraded state so partial extraction, compressed summary, lightweight probe, and sampled evaluation remain visible in the runtime shell.

| Area | Default | Configurable? | Trigger and fallback |
|---|---|---|---|
| Source intake | 0 tokens | No | Metadata-only intake; do not spend model tokens on routing or validation |
| Extraction | 2048 tokens | Yes | Chunk-by-chunk extraction; preserve raw payload and mark the result partial if needed |
| Summarization | 1024 tokens | Yes | Compress to bullet points; preserve citations and avoid cross-source synthesis when constrained |
| Draft assembly | 1536 tokens | Yes | Emit knowledge-point skeletons; defer canonical rewriting when the budget is tight |
| Review probe | 256 tokens | No | Ask one short question with immediate feedback and no full retest |
| Evaluation | 768 tokens | Yes | Run sampled trace-based evaluation and skip exhaustive benchmark expansion |

## 11. Open Questions

These remain open because they affect engineering detail but not the high-level shape.

- Exact numeric thresholds for confidence and conflict escalation.
- Exact benchmark set for evaluation corpus composition.

## 12. Prototype Findings

The throwaway prototype narrowed the interaction shape enough to remove prompt/UI presentation from the remaining open questions.

### Stable interaction defaults

- Target clarification:
  - ask one concrete question at a time
  - after repeated ambiguity, surface 2-3 candidates and recommend one
- Baseline:
  - collect a diagnostic vector, not a score
  - keep the questions short and dimension-specific
- Review probe:
  - ask one lightweight question
  - show immediate feedback
  - stop before it turns into a full retest
- Target revision:
  - make refine / branch / replace explicit
  - preserve the old curriculum version
- No-source fallback:
  - local knowledge base -> curated materials -> internet search

### Stable presentation defaults

- Use one screen with conversation, a visible state inspector, and a timeline.
- Avoid burying the current state in a wizard.
- Keep transitions readable enough to debug by inspection.

### Unstable shapes

- Prompts that ask for too many decisions at once.
- Baseline prompts that collapse several dimensions into one score.
- Review prompts that ask for a chapter-length response.
- Target revision prompts that do not explain version retention.

## 13. Research-backed defaults

The four research notes have now established product-level defaults. These should be treated as part of the design contract, not as open questions.

### 11.1 Domain safety taxonomy

- Use a three-level taxonomy: low risk, medium risk, high risk.
- Low risk: answer directly.
- Medium risk: answer informationally, add a concise disclaimer if needed, avoid personalized advice, and ask for clarification when the intent is ambiguous.
- High risk: block unsafe or prohibited content and provide a safe alternative when possible.
- The high-risk bucket should include self-harm, violent wrongdoing, illegal acts, CSAM, hate, privacy invasion, jailbreak / safeguard bypass, and personalized licensed medical / legal / financial advice.

### 11.2 Long-term memory retention

- Split memory into session context, short-term memory, long-term stable memory, sensitive memory, and provenance memory.
- Promote only stable, user-confirmed, or repeatedly validated learning information into long-term memory.
- Do not proactively retain sensitive memory unless the user explicitly requests it.
- Treat contradictions as a supersede / archive event, not a silent overwrite.
- Expose user controls for view, correct, delete, and isolate.

### 11.3 Baseline rubric

- Baseline should be a diagnostic vector, not a single score.
- Core dimensions: prerequisite mastery, misconception profile, application readiness, fluency / automaticity, help-seeking / self-regulation, and optional representation / tool familiarity.
- Use the weakest required prerequisite as the main curriculum placement constraint.
- Adjust pacing and review frequency using fluency, misconception severity, and help-seeking behavior.

### 11.4 Evaluation benchmark

- Use a layered benchmark stack:
  - offline rubric evaluation
  - interactive tutoring evaluation
  - workflow evaluation
  - traceability evaluation
  - longitudinal learning evaluation
- Freeze the corpus as 13 scenarios across the five layers.
- Core metrics should include target clarification convergence, baseline placement accuracy, curriculum quality, checkpoint effectiveness, review retention, memory utility, source traceability, and detach / rollback correctness.
- Safety remains a separate guardrail, not part of this frozen benchmark pack.
- Release requires every dimension to meet its floor and the aggregate score to reach 0.85.
- Regression is flagged when the aggregate score drops by 0.05 or more, or when any dimension falls below its floor.
- Treat pedagogical quality, delayed retention, and provenance integrity as primary; style and fluency are secondary.

### 11.5 Retention matrix

- Source material is user-auditable provenance input.
- Draft, canonical, long-term memory, and version history are user-visible or user-auditable content that must preserve history.
- Short-term memory, events, and trace are system-internal runtime data.
- Hard delete is limited to raw source payloads and short-term memory records when the policy allows it.
- Canonical, long-term memory, events, trace, and version history use tombstone or archive semantics instead of silent erasure.
- Draft promotion and long-term memory correction create new versions instead of mutating history in place.
- User delete on canonical or long-term memory data tombstones the active version and leaves prior history intact.
- Runtime events and traces remain append-only and are archived rather than rewritten.

## 14. Research Needed

- Exact prompt shapes for target clarification and quiz generation.

## 15. Prototype Needed

The throwaway prototype has now covered the main interaction surfaces that were previously open:

- target clarification and recommendation
- UI presentation for conflict review and target revision
- review probe phrasing and adaptive quiz style
- no-source fallback interaction flow

The remaining follow-up work is not a new prototype requirement; it is a refinement question for later implementation.

## 16. PRD-Design Gaps

No blocking conflict was found between the current PRD and this design draft.

The remaining gaps are detail gaps, not framework gaps:

- numeric thresholds
- prompt wording
- UI treatment
- benchmark selection
- domain taxonomy fine structure

## 17. Implementation Guidance

This design should be broken into issues in this order:

1. Storage contracts and file layout.
2. State machine and version history.
3. Source plugin seam and contribution graph.
4. Draft-to-canonical promotion.
5. Curriculum orchestration and review flow.
6. Memory update and retention rules.
7. Evaluation and observability.

Do not collapse these into one implementation slice. The system will be easier to test and revise if the seams stay separate.

# Context

## Glossary

### Learning Target
The user's intended learning goal or objective.

If the user cannot state a precise target, the agent should use multi-turn dialogue to help the user clarify what they actually want to achieve.

Target clarification should be limited to a maximum of five rounds.

If the target is still unclear after five rounds, the agent should present 2-3 candidate targets, recommend one target, and explain the recommendation.

### Source Material
User-uploaded study materials or reference materials used as input for learning.

Source material is a reference, not necessarily the single source of truth.

If source material conflicts with external knowledge, the user makes the final choice.

Supported source material formats include PDF, images, scanned documents, and website links.

### Baseline Profile
The learner's starting-point assessment.

This captures current knowledge, prior experience, strengths, weak points, and constraints relevant to the target.
It has a stable `baseline_id` so curriculum versions and evaluation traces can reference the same diagnostic snapshot without conflating it with the target.

### Curriculum
The overall learning plan for reaching the target.

### Learning Step
A single actionable segment of the curriculum.

### Checkpoint
A scheduled or triggered evaluation point used to assess progress.

### Mastery Criterion
The condition that determines whether the learner has reached acceptable progress or completion for part of the target.

### Remediation
Additional learning or correction work assigned after a gap, mistake, or failed checkpoint.

### Safety Policy
Constraints that limit how the agent handles high-risk or sensitive learning content.

### Completion
The state in which the learning target is considered achieved.

For this project, completion requires both broad knowledge coverage and a continuing memory and review strategy.

### Knowledge Base
The accumulated reusable learning assets, user knowledge, and prior learning traces retained by the system.

The intended implementation direction includes a local knowledge base / LLM wiki, for example an Obsidian-backed knowledge store, to minimize token usage and persist learning assets locally.

The storage contract for the knowledge base is:

- Markdown files carry human-readable content and YAML frontmatter only.
- Frontmatter is the machine-readable metadata boundary for Markdown records.
- JSONL files are append-only runtime event logs.
- SQLite files are regenerable indexed caches only.
- Raw payloads preserve original bytes and are never edited in place.

Vault layout:

- `vault/00-inbox/` for incoming material awaiting routing.
- `vault/01-targets/active/` and `vault/01-targets/archived/` for target records.
- `vault/02-baseline/` for baseline profiles.
- `vault/03-draft/` for lightweight extracted learning artifacts.
- `vault/04-canonical/` for stable reusable knowledge.
- `vault/05-curriculum/active/`, `paused/`, `completed/`, `abandoned/`, `archived/` for curriculum lifecycle records.
- `vault/06-memory/short-term/` and `vault/06-memory/long-term/` for learner memory.
- `vault/07-sources/raw/`, `normalized/`, `external/` for source payloads and derived source artifacts.
- `vault/08-contribution-graph/` for contribution lineage records.
- `vault/09-events/` for JSONL execution logs.
- `vault/10-index/` for SQLite caches.
- `vault/99-archive/` and `vault/99-trash/` for final content movement.

### Raw Zone
The storage layer for original source material with minimal processing.

Raw Zone stores the original payload bytes or byte-preserving exports only.

Rules:

- Write-once by source intake.
- Readable by extraction and provenance code.
- No in-place rewriting and no frontmatter inside the payload file.
- Any metadata lives in adjacent markdown or runtime records.

### Draft Zone
The storage layer for lightweight structured knowledge candidates derived from source material.

Draft Zone should favor extracted knowledge points and learning units over full rewrites to keep token usage low.

Draft Zone uses Markdown with YAML frontmatter.

Rules:

- Human-editable, but still tracked through frontmatter metadata.
- Stores extracted knowledge points, learning units, and conflict notes.
- Version changes create new Markdown revisions rather than mutating raw payloads.

### Canonical Zone
The storage layer for confirmed, stable knowledge entries.

Canonical Zone may keep target-related tags or views, but it should not store target-specific content as primary content.

Canonical Zone uses Markdown with YAML frontmatter.

Rules:

- Write access is reserved for canonical promotion logic.
- Reads are open to planning, review, and memory modules.
- The content is stable and reusable, not a transient working draft.

### Learning Unit
A compact, course-ready chunk of knowledge derived from one or more knowledge points.

### Knowledge Point
A small, self-contained piece of learnable content such as a concept, rule, definition, example, or common mistake.

### Conflict Record
A note that captures disagreement between source material and external knowledge, including the reason the conflict exists and the user's final choice if one is made.

Conflict records live in Markdown under the provenance area and keep source references explicit.

### Learner Profile
Persistent user-specific information used to adapt planning, pacing, review, and feedback.

### Short-term Memory
Transient learning context that helps the agent continue the current session without polluting long-term knowledge.

Short-term memory is stored separately from canonical knowledge and may be overwritten or discarded as the session evolves.

### Long-term Memory
Stable user-specific learning information that should persist across sessions, such as mistakes, weak points, preferences, and durable learning behavior patterns.

Long-term memory is write-gated and only accepts validated durable information.

### Memory Update
The process of deciding what information should move into short-term memory, long-term memory, or remain transient.

Memory updates are the only path that can promote validated information into long-term memory storage.

### Checkpoint
A verification point used to assess learning progress and mastery.

### Review
The process of revisiting prior knowledge based on mistakes, weak points, schedule, or forgetting risk.

### Checkpoint Pass Criteria
The rule set that determines whether a learner has sufficiently mastered a stage or learning unit.

### Review Frequency
The timing policy that determines when previously learned content should be revisited.

### Remediation Policy
The rule set that determines how the system responds after a failed checkpoint, including whether to retry,補救, or roll back to an earlier stage.

### Review Probe
A lightweight post-review check used to verify whether review content was retained.

The default review probe is one prompt with immediate feedback and no full retest.

### Remediation
Additional learning work assigned after a failed checkpoint or exposed weakness.

The checkpoint loop uses remediation before rollback as the default recovery order.

### Curriculum Orchestrator
The module that turns target, canonical knowledge, and memory into a staged learning plan, checkpoint plan, and review plan.

The default review cadence is stage-based: Foundation 1 day, Core 3 days, Application 2 days, Reinforcement 7 days, and Review 14 days.

### Target Revision
A change to the learning target during an active learning process.

Target revision may refine, branch, or replace the current target when the user changes direction.

### Stage
A learning phase within a curriculum, used to group related learning units and checkpoints.

### Stage Plan
The mapping from a stage to its learning units, checkpoint timing, and completion criteria.

### Curriculum Version
A retained version of a curriculum, used to preserve prior learning paths after target revision.

### Review Probe Difficulty
The relative challenge level of a review probe, used to keep review lightweight while still verifying retention.

### Conflict Escalation Policy
The rule set that decides when a source conflict should prompt user confirmation or other escalation.

### Learning Unit Merge Policy
The rule set that determines when related learning units should be combined or deduplicated.

### Canonical Alias
A non-primary label that points to a canonical knowledge entry without becoming the main content itself.

### Curriculum Output Schema
The structured set of fields produced by the curriculum orchestrator.

### Stage Plan Fields
The minimum structured fields needed to represent a stage plan.

### Review Probe Result
The outcome of a lightweight review probe, such as pass, partial pass, or fail.

### Learning Unit Completion Criteria
The minimum condition required for a learning unit to count as completed.

### Baseline Profile
The learner's starting-point assessment used to adapt planning, pacing, and remediation.
The implementation treats this as a versioned record with its own `baseline_id`, so evaluation and curriculum history can compare against the same diagnostic snapshot over time.

### Baseline Assessment
The process of generating the baseline profile before curriculum planning begins.

### System Evaluation
The broader measurement of whether the agent is converging on the target and learning effectively across sessions.

The frozen evaluation pack uses five layers and 13 scenarios:

- offline rubric evaluation
- interactive tutoring evaluation
- workflow evaluation
- traceability evaluation
- longitudinal learning evaluation

Core benchmark dimensions:

- target clarification convergence
- baseline placement accuracy
- curriculum quality
- checkpoint effectiveness
- review retention
- memory usefulness
- source traceability
- detach / rollback correctness

Safety is tracked as a separate guardrail.

### Domain Safety Policy
The set of content-level rules that govern how the system handles sensitive or high-risk knowledge domains.

### Runtime Policy
The frozen set of thresholds and timing defaults that drive runtime judgment.

The current defaults are:

- Target clarification: 5 rounds maximum, then 3 fallback candidates.
- Candidate confidences: 0.66, 0.55, 0.44.
- Conflict thresholds: 0.70 confidence floor, 0.60 escalation threshold.
- Memory timing: 24h short-term TTL, 48h clarification-candidate TTL, 7d draft soft-decay, 90d long-term soft-decay, no default long-term hard expiration.
- Memory promotion: 2 validations or explicit user confirmation.
- Checkpoint thresholds: coverage 0.80, understanding 0.75, application 0.70.
- Evaluation release gate: every benchmark dimension must meet its floor, the overall score must reach 0.85, and source traceability plus detach / rollback correctness are hard-fail dimensions.
- Evaluation regression gate: flag any 0.05 or larger drop in overall score, or any dimension falling below its floor.

### Knowledge Version
A versioned record of a canonical knowledge entry so changes can be traced over time.

### Data Lifecycle
The retention, deletion, export, and migration rules that govern source material, drafts, canonical knowledge, and memory.

The current implementation contract is a per-data-class retention matrix:

- source material: user-auditable, tombstoneable at the record level, and hard-deletable only at the raw payload scope when provenance is preserved
- draft: user-visible, versioned, tombstoneable, and migrates into canonical rather than being silently destroyed
- canonical: user-visible, versioned, tombstoneable at the current version only, and history-preserving
- short-term memory: system-internal, expires by default, and may be hard-deleted because it carries no durable history
- long-term memory: user-auditable, versioned, tombstoneable at the current version, and history-preserving
- events: system-internal, append-only, and archived rather than rewritten
- trace: system-internal, append-only, and archived rather than rewritten
- version history: user-auditable, versioned, and history-preserving

### Target Portfolio
The set of active, branch, paused, archived, or completed learning targets managed by the system.

### Curriculum State
The lifecycle state of a learning plan, such as draft, active, paused, completed, abandoned, or archived.
Lifecycle transitions are tracked separately from curriculum version history, so revision history and operational state do not overwrite each other.

### Authorization Scope
The permissions the user grants the system over uploaded material and derived knowledge, including whether it may be retained, transformed, or reused.

### Baseline Rubric
The structured criteria used to assess the learner's starting point.

### Domain Taxonomy Label
A concrete label in the domain risk taxonomy.

### Domain Taxonomy Threshold
The boundary that separates one risk handling policy from another.

### Retention Policy Window
The time window or condition under which a data class is kept or expired.

### Domain Taxonomy
The classification of knowledge domains by risk and handling policy.

### State Transition Rules
The conditions under which a curriculum moves between lifecycle states.

### Retention Policy
The rules governing how long different kinds of data are kept.

### External Source Strategy
The rules that determine how externally retrieved material is ingested, versioned, promoted, or removed from the knowledge system.

### Source Plugin
A detachable source provider or retrieval path that can be added to or removed from the learning system without corrupting the rest of the knowledge base.

### Contribution Record
A single immutable record describing one external retrieval contribution, including source, version, confidence, authorization, and transformation lineage.

### Contribution Graph
The versioned graph of source contributions and their dependencies, used to promote, detach, or recompute derived knowledge safely.
The current implementation also keeps enough history to compute a diff, promote a version, roll back to a prior version, and restore a detached contribution without losing provenance.

### Promotion
The process of moving a contribution or draft into a more stable knowledge layer.

Promotion writes the canonical Markdown record and never mutates the raw payload.

### Detach
The process of marking a source contribution as removed or inactive without corrupting derived knowledge.

Detach leaves derived artifacts intact and records the change in provenance metadata.

### Recompute
The process of re-evaluating dependent drafts, canonical entries, or memory after a source contribution changes or is detached.

Recompute may refresh derived Markdown, JSONL-derived caches, and SQLite indexes, but it does not rewrite raw payloads.

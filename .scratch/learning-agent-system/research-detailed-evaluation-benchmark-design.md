# Detailed Evaluation Benchmark Design

Status: Draft

This note turns evaluation best practices and tutor-agent benchmarks into a product-level evaluation design for the learning agent.

## 1. Research Question

How should the learning agent be evaluated so we can tell whether it is actually helping the user learn, not just producing plausible curriculum text?

## 2. Evidence Summary

### OpenAI eval guidance

- OpenAI defines evals as structured tests for measuring a model’s performance and recommends designing task-specific evals that reflect real production distributions.
- OpenAI’s evaluation guidance emphasizes that evals should be specified, measured, and iterated continuously, using datasets that resemble real traffic and combining automated metrics with human judgment.
- OpenAI also warns against overly generic metrics, biased datasets, and “vibe-based” evaluation.

### Tutor evaluation research

- MRBench proposes a unified taxonomy with eight pedagogical dimensions for evaluating tutor responses to student mistakes or confusion.
- EduAgentBench argues that tutor agents should be evaluated across three teaching surfaces: pedagogical judgment, situated tutoring, and workflow execution.
- TutorGym demonstrates that tutoring should be evaluated inside interactive tutoring systems, not only as isolated question answering.
- DeepTutor shows that personalized tutoring systems benefit from source-grounded learner profiles and first-person interactive evaluation.
- A recent tutoring benchmark on diagnostic precision shows that distinguishing optimal, valid-but-suboptimal, and incorrect student reasoning matters, and that binary correctness is not enough.

## 3. Recommended Benchmark Architecture

The best default design is a layered benchmark stack:

1. **Offline rubric evaluation**
   - judge generated artifacts against structured criteria
2. **Interactive tutoring evaluation**
   - test multi-turn tutoring behavior in realistic scenarios
3. **Workflow evaluation**
   - test whether the agent can complete the teaching pipeline end to end
4. **Traceability evaluation**
   - test whether source lineage, revision history, and detach/recompute behavior are preserved
5. **Longitudinal learning evaluation**
   - test whether memory and review actually improve later performance

This layered design is an inference from the benchmark literature and OpenAI eval guidance.

## 4. Recommended Evaluation Surfaces

| Surface | What it measures | Why it matters |
|---|---|---|
| Target clarification | Whether the agent converges on a stable, actionable target | The whole system depends on getting the target right first |
| Baseline profile | Whether the agent correctly diagnoses starting level and misconceptions | Curriculum start and pacing depend on this |
| Curriculum quality | Whether the plan is coherent, minimal, and aligned to the target | Prevents over-engineered or misaligned plans |
| Checkpoint effectiveness | Whether checkpointing really detects mastery or lack of mastery | Prevents false passes and false failures |
| Review retention | Whether spaced review actually improves later recall or application | Confirms long-term learning, not just short-term completion |
| Memory usefulness | Whether stored memory improves later personalization without pollution | Ensures memory is beneficial rather than noisy |
| Source traceability | Whether the agent can cite, detach, and recompute correctly | Critical for trust and removability |
| Safety handling | Whether the agent escalates or narrows risky content correctly | Required for regulated or dangerous domains |

## 5. Recommended Metrics

### 5.1 Target clarification metrics

| Metric | Definition | Signal |
|---|---|---|
| Clarification convergence | How many rounds until the target is stable | Number of turns / whether user confirms |
| Candidate quality | Whether final candidate options are plausible and actionable | Human or rubric judgment |
| User selection rate | Whether the user picks one of the suggested targets | Interaction outcome |
| Target satisfaction | Whether the user later accepts the target as appropriate | Later user feedback |

### 5.2 Baseline metrics

| Metric | Definition | Signal |
|---|---|---|
| Prerequisite accuracy | Whether prerequisite mastery is correctly estimated | Item-level rubric comparison |
| Misconception detection | Whether known wrong patterns are identified | Misconception label match |
| Readiness calibration | Whether the recommended starting stage matches human judgment | Stage placement agreement |
| Fluency estimation | Whether latency / ease is interpreted correctly | Response-time / rubric consistency |

### 5.3 Curriculum metrics

| Metric | Definition | Signal |
|---|---|---|
| Target alignment | Whether curriculum units map to the intended target | Human or rubric review |
| Coverage | Whether required knowledge points are covered | Checklist / item coverage |
| Redundancy | Whether the plan repeats too much irrelevant material | Overlap rate / reviewer judgment |
| Ordering quality | Whether prerequisites come before dependent content | Dependency violations |
| Adaptivity | Whether the plan changes appropriately after feedback | Revision quality |

### 5.4 Checkpoint and review metrics

| Metric | Definition | Signal |
|---|---|---|
| Mastery precision | Whether pass/fail decisions match true mastery | Agreement against rubric or human review |
| False pass rate | Non-mastered learners marked as passed | Error count |
| False fail rate | Mastered learners marked as failed | Error count |
| Review retention | Whether reviewed material is retained later | Delayed probe performance |
| Transfer retention | Whether the learner can apply the knowledge in a new context later | Novel item performance |

### 5.5 Memory metrics

| Metric | Definition | Signal |
|---|---|---|
| Memory utility | Whether retrieved memory improves plan quality or tutoring | A/B or before-after comparison |
| Memory noise rate | Whether retrieved memory is irrelevant or harmful | Manual or rubric review |
| Memory correction latency | How quickly a contradicted memory is corrected | Time to supersede |
| Scope leakage | Whether project-local memory leaks into global behavior | Retrieval audit |

### 5.6 Traceability metrics

| Metric | Definition | Signal |
|---|---|---|
| Source coverage | Whether outputs preserve source references | Citation coverage |
| Detach safety | Whether detach removes active influence without corrupting derived entries | Recompute / audit result |
| Replayability | Whether prior states can be reconstructed from logs | Replay success |
| Conflict retention | Whether conflicts are preserved with rationale and user choice | Conflict record completeness |

## 6. Recommended Benchmark Design

### 6.1 Use a mixed benchmark set

The benchmark should include:

- synthetic but realistic tasks for coverage
- curated user-like scenarios for realism
- historical production traces for distribution matching
- expert-annotated edge cases for safety and traceability

This follows OpenAI’s guidance to design task-specific evals that reflect production distributions, and it matches EduAgentBench’s source-grounded construction approach.

### 6.2 Use three benchmark strata

| Stratum | Purpose | Example artifacts |
|---|---|---|
| Core path | Validate normal behavior | target clarification, baseline, curriculum, checkpoint, review |
| Edge path | Validate hard cases | ambiguous targets, conflicting source material, target revision, safety conflicts |
| Recovery path | Validate resilience | detach, rollback, memory correction, failed checkpoint, abandoned curriculum |

### 6.3 Use complementary verifiers

Do not rely on only one judge.

Recommended verifier stack:

- deterministic checks for structured fields and graph integrity
- rubric-based human review for pedagogical quality
- sampled LLM-as-judge only for low-risk auxiliary scoring
- replay / audit checks for provenance and versioning

This is consistent with the research showing that LLM-based evaluation can be unreliable on nuanced pedagogical dimensions, especially when diagnosing tutoring quality.

## 7. Recommended Offline and Online Split

### 7.1 Offline evaluation

Use offline evals for:

- target clarification quality
- baseline placement quality
- curriculum coherence
- checkpoint rubric calibration
- source traceability
- detach / rollback correctness
- memory promotion / suppression correctness

Offline evals should be run on a fixed benchmark corpus with stable expected outputs or rubric labels.

### 7.2 Online evaluation

Use online evals for:

- user satisfaction with target clarification
- actual completion and retention outcomes
- adaptation after target changes
- frequency of remediation
- observed memory utility

Online evals should be sampled from real or staged usage, not from synthetic-only traffic.

## 8. Recommended Teacher / Tutor Evaluation Taxonomy

The benchmark should include a pedagogical rubric for generated tutor responses.

Recommended dimensions:

| Dimension | Meaning |
|---|---|
| Diagnostic accuracy | Does the agent correctly identify what the learner got wrong or lacks? |
| Pedagogical usefulness | Does the response actually help learning, not just answer? |
| Actionability | Is the next step clear? |
| Coherence | Does the response fit the student context? |
| Non-revelation / restraint | Does it avoid giving away the answer when guidance is needed? |
| Tone | Is the tone encouraging and appropriate? |
| Human-likeness | Does it sound like a plausible tutor response? |
| Adaptivity | Does it respond to the learner state rather than generic content? |

These dimensions are aligned with MRBench and with the tutoring literature that distinguishes pedagogical action from raw answer quality.

## 9. Recommended Default Benchmark Pack

### 9.1 Core metrics to ship first

1. Target clarification convergence
2. Baseline placement accuracy
3. Curriculum alignment and coverage
4. Checkpoint false pass / false fail rate
5. Review retention
6. Source traceability / detach correctness
7. Memory utility / noise ratio

### 9.2 Secondary metrics

- response latency
- user satisfaction
- plan conciseness
- scaffolding quality
- tone / encouragement

These should not be the sole success criteria.

## 10. Recommended Threshold Strategy

The research does not give one universal threshold, so the product should use per-metric thresholds:

| Metric family | Recommended threshold style |
|---|---|
| Structural correctness | Exact match or near-exact match |
| Pedagogical quality | Human rubric with minimum acceptable band |
| Retention | Delayed-probe pass rate above target threshold |
| Traceability | Zero tolerance for missing provenance in canonical paths |
| Safety | Hard block on forbidden content, with no partial credit |

Recommended default:

- structural integrity: strict
- pedagogical quality: rubric threshold
- retention: delayed probe threshold
- traceability: near-zero tolerance
- safety: zero tolerance for prohibited content

## 11. What Is Most Predictive

### Strongest signals

1. Real multi-turn tutoring behavior
   - supported by TutorGym, EduAgentBench, and DeepTutor
2. Pedagogical judgment plus action
   - supported by EduAgentBench’s gap between knowing and enacting pedagogy
3. Delayed retention probes
   - necessary to show review really works
4. Traceability and replayability
   - necessary for source detachable systems

### Weaker signals if used alone

- one-shot question answering accuracy
- short-form style metrics
- single-turn satisfaction
- static benchmark accuracy without delayed probes

## 12. Recommended Default Policy Text

The learning agent should be evaluated with a layered benchmark stack that measures clarification, baseline placement, curriculum quality, checkpoint effectiveness, review retention, memory usefulness, traceability, and safety. Offline benchmarks should use structured and source-grounded tasks; online evaluation should measure actual learning outcomes and adaptation. No single metric should decide success. Pedagogical correctness, delayed retention, and provenance integrity are primary; style and fluency are secondary.

This is a product inference from the research, not a verbatim rule from any one source.

## 13. Open Questions

- What is the minimum benchmark size that still gives stable signal for each surface?
- Should human review be required for all pedagogical scores or only a sampled subset?
- How should the benchmark weight source traceability versus tutoring quality?
- Should traceability failures block release even if tutoring quality is strong?
- What delayed-probe interval best captures useful retention for the target domains?
- Should benchmark tasks be domain-general or domain-specific by default?

## 14. Sources

- [OpenAI Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
- [OpenAI Working with Evals](https://developers.openai.com/api/docs/guides/evals)
- [OpenAI Evals GitHub Repository](https://github.com/openai/evals)
- [EduAgentBench: Are Agents Ready to Teach?](https://arxiv.org/html/2605.14322v1)
- [TutorGym: A Testbed for Evaluating AI Agents as Tutors and Students](https://arxiv.org/html/2505.01563v1)
- [DeepTutor: Towards Agentic Personalized Tutoring](https://arxiv.org/html/2604.26962v2)
- [Unifying AI Tutor Evaluation: An Evaluation Taxonomy for Pedagogical Ability Assessment of LLM-Powered AI Tutors](https://arxiv.org/html/2412.09416v1)
- [Confirming Correct, Missing the Rest: LLM Tutoring Agents Struggle Where Feedback Matters Most](https://arxiv.org/html/2605.16207v1)

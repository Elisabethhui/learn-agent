# Baseline Rubric Scoring Items

Status: Draft

This note turns diagnostic-assessment and adaptive-learning evidence into a baseline rubric for the learning agent.

## 1. Research Question

What should the baseline profile score, how should it be divided into rubric items, how should scores be binned, and how should the result influence curriculum starting point, pace, and review frequency?

## 2. Evidence Summary

### Cognitive diagnostic assessment and adaptive testing

- Cognitive diagnostic assessment is designed to infer which specific skills or attributes learners have mastered, rather than produce only a single total score.
- The core method is to construct a detailed theory of the knowledge and skills being measured and to map test items to those attributes.
- Diagnostic assessment systems are often organized around fine-grained KCs / attributes, with item banks that intentionally target misconceptions and prerequisite structure.
- Commercial and research examples use short diagnostic sets, sometimes with only a handful of items per standard, because the purpose is classification and instructional placement rather than broad summative grading.

### Adaptive instructional systems and learner models

- Adaptive instructional systems use learner models to estimate current knowledge and to decide when to repeat practice, move on, or adjust scaffolding.
- Prior knowledge and learning rate are treated as important student-level factors.
- When student learning rates differ, using population-level defaults causes systematic placement and pacing errors.
- Mastery decision rules are frequently used to determine when to progress.

### Response time, hints, and self-regulation

- Accuracy alone is often insufficient for a full learning picture.
- Response time can add predictive value for fluency / automaticity and can improve prediction when accuracy is noisy or easy to game.
- Hint-taking behavior is a meaningful learner-behavior signal and should be modeled separately from plain correctness.
- Self-regulated learning literature distinguishes metacognitive processes such as task orientation, planning, monitoring, and evaluation from cognitive and affective processes.

### Diagnostic math assessment and tutoring design

- Diagnostic assessments can be designed to target misconceptions and prerequisite concepts.
- Free-response items can expose thought process and misconceptions, but they are more expensive to score and may be more stringent than multiple-choice items.
- Error reflection can be useful in some contexts, but it is not always a strong stand-alone signal; prior knowledge still matters.

## 3. Recommended Default Rubric

The best default baseline is not a single score. It is a small rubric vector over prerequisite mastery, misconception risk, application readiness, fluency, and learning regulation.

### 3.1 Core rubric dimensions

| Dimension | What it measures | Scoring definition | Suggested scale | Primary use |
|---|---|---|---|---|
| Prerequisite mastery | Whether the learner already knows the prerequisite KCs for the target | Can the learner correctly recognize, recall, and explain the prerequisite concepts or procedures? | 0-3 | Decide starting stage and amount of prerequisite review |
| Misconception profile | Whether the learner holds known wrong beliefs or systematic errors | Does the learner repeat a known misconception, or only make occasional mistakes? | 0-3 | Decide remediation depth and error-focused practice |
| Application readiness | Whether the learner can apply knowledge in new contexts | Can the learner solve novel or slightly altered problems, not just repeat memorized patterns? | 0-3 | Decide whether to start with foundation drill or application-first practice |
| Fluency / automaticity | Whether the learner can answer accurately with workable speed | Are correct answers slow, moderate, or fluent enough for the current level? | 0-3 | Decide practice density and spacing frequency |
| Help-seeking / self-regulation | Whether the learner can use hints, planning, monitoring, and review well | Does the learner ask for help appropriately, plan work, and notice errors? | 0-3 | Decide scaffolding level and review prompting |
| Representation / tool familiarity | Whether the learner can read the format required for the target | Is the learner comfortable with notation, code, diagrams, formulas, or source format? | 0-2 optional | Decide whether format support is needed before domain teaching |

### 3.2 Recommended scale semantics

Use the same 4-point semantic scale across the main rubric dimensions:

| Score | Meaning | Operational label |
|---|---|---|
| 0 | No evidence / missing prerequisite / frequent failure | Absent |
| 1 | Partial or fragile knowledge, frequent prompting needed | Fragile |
| 2 | Mostly workable but inconsistent, still needs support | Partial |
| 3 | Stable and ready for more advanced work | Ready |

For representation / tool familiarity, a 3-point scale is usually enough:

| Score | Meaning |
|---|---|
| 0 | Unfamiliar |
| 1 | Usable with support |
| 2 | Comfortable |

## 4. What Each Dimension Should Ask

The rubric should be operationalized with concrete evidence prompts, not broad labels.

| Dimension | Example scoring items |
|---|---|
| Prerequisite mastery | Can the learner define the prerequisite concept? Can they solve one direct item? Can they explain why the answer is correct? |
| Misconception profile | Does the learner choose a known distractor? Do they repeat the same wrong rule? Do they confuse adjacent concepts? |
| Application readiness | Can the learner handle a new wording, a new surface form, or a small transfer task? |
| Fluency / automaticity | Is the answer correct within a reasonable latency? Does correctness collapse under time pressure? |
| Help-seeking / self-regulation | Does the learner use hints too early, too late, or appropriately? Can they plan the next step and monitor errors? |
| Representation / tool familiarity | Can the learner read the notation, code, diagram, or document format that the target requires? |

## 5. Recommended Thresholds

These thresholds are product recommendations inferred from the research pattern of mastery-based adaptive systems, diagnostic classification, and pacing models.

### 5.1 Starting stage

| Baseline pattern | Recommended curriculum start |
|---|---|
| Prerequisite mastery 0-1 on any required core prerequisite | Start at Foundation and add prerequisite remediation |
| Prerequisite mastery mostly 2, but misconceptions 0-1 | Start at Foundation/Core boundary with targeted remediation |
| Prerequisite mastery mostly 2-3 and application readiness 1-2 | Start at Core |
| Prerequisite mastery 3 and application readiness 2-3 | Start at Core or Application, depending on target difficulty |
| Representation / tool familiarity 0 | Insert an upfront format-onboarding step before content teaching |

### 5.2 Pace and difficulty

| Baseline pattern | Recommended pace |
|---|---|
| Fluency 0-1 | Slower pace, smaller learning units, more immediate feedback |
| Fluency 2 | Moderate pace, mixed practice, standard review spacing |
| Fluency 3 | Faster progression, more transfer tasks, less redundant drill |

### 5.3 Review frequency

| Baseline pattern | Recommended review behavior |
|---|---|
| Misconception profile 0-1 | Very short review cycle, same-session reinforcement or next-day revisit |
| Misconception profile 2 | Standard spaced review with targeted probes |
| Misconception profile 3 | Normal spaced review, mostly maintenance |
| Help-seeking / self-regulation 0-1 | Add more prompts, hints, and explicit review instructions |
| Help-seeking / self-regulation 2-3 | Use lighter scaffolding and more autonomous review |

## 6. Recommended Default Rubric Form

The rubric should be implemented as a vector of per-KC or per-prerequisite ratings, not a single global score.

Recommended structure:

1. Define the target into prerequisite KCs.
2. Score each KC on the 0-3 mastery scale.
3. Record misconception flags for each KC.
4. Record fluency / latency as a separate signal.
5. Record help-seeking / self-regulation as a separate signal.
6. Collapse the vector into a curriculum start recommendation.

Why this is the default:

- It matches the cognitive diagnostic assessment model, which is built around attribute mastery rather than only one total score.
- It matches adaptive-learning systems that need to decide whether to repeat, advance, or remediate.
- It keeps the rubric interpretable to users and maintainers.

## 7. Recommended Default Threshold Rules

These are the simplest rules that are still aligned with the evidence:

- If any core prerequisite is 0, do not start above Foundation.
- If most core prerequisites are 1, start at Foundation and include remediation.
- If most core prerequisites are 2 and misconception risk is low, start at Core.
- If prerequisites are 3 but application readiness is 1, move to Core with transfer-heavy practice before Application.
- If fluency is low but conceptual correctness is acceptable, keep the learner in more repetition-heavy practice rather than treating them as fully ready.
- If help-seeking is weak, keep guidance more explicit even when conceptual knowledge is adequate.

## 8. Which Dimensions Are Most Predictive

### Strongest signals

1. Prior knowledge / prerequisite mastery
   - Strongly supported by cognitive diagnostic assessment, diagnostic tests, and learner-model literature.
2. Learning rate / pace sensitivity
   - Supported by AIS and learner-model research showing that population-level pace assumptions create systematic errors.
3. Accuracy plus response time
   - Supported by modeling research showing response time adds predictive value, especially when accuracy alone is noisy.

### Useful secondary signals

4. Misconception profile
   - Useful because diagnostic systems are explicitly built to detect misconception patterns and instructional targets.
5. Hint-taking / help-seeking behavior
   - Useful for adaptive scaffolding, but not usually enough on its own to determine mastery.
6. Metacognitive regulation
   - Useful for scaffolding and review planning, especially for self-directed learning.

### Weak or risky as primary signals

7. Self-reported confidence alone
   - Often noisy and should not drive placement by itself.
8. Generic motivation alone
   - Important for engagement, but too unstable to be the main placement metric.
9. One-off performance on a single item
   - Too brittle for baseline placement unless backed by a small item set or repeated evidence.

## 9. What Is Easy to Overfit or Misuse

| Risky scoring choice | Why it is weak | Better alternative |
|---|---|---|
| Single total score only | Hides why the learner needs help | Use a per-KC vector plus misconception flags |
| One diagnostic item per skill | Too noisy and fragile | Use small item sets per construct |
| Overweighting self-confidence | Learners often miscalibrate | Treat as auxiliary only |
| Overweighting motivation | Fluctuates heavily by context | Keep as a secondary note, not a gate |
| Treating all wrong answers equally | Wrong answers can come from guessing, slips, or misconceptions | Record error type and explanation |
| Using free-response only | More diagnostic, but can be too expensive and strict | Mix free-response with carefully designed objective items |
| Using raw accuracy alone | Misses fluency and process quality | Combine accuracy with latency and hint behavior |

## 10. Recommended Mapping to Curriculum

| Baseline signal | Curriculum effect |
|---|---|
| Low prerequisite mastery | Start earlier and add prerequisite review |
| High misconception risk | Add remediation before moving forward |
| Low application readiness | Delay transfer tasks; increase worked examples |
| Low fluency | Increase repetition and reduce stage width |
| Weak help-seeking | Add more explicit scaffolds, hints, and reflection prompts |
| Strong readiness across the board | Compress Foundation and move faster into Core / Application |

## 11. Recommended Default Policy Text

The baseline profile should not be a general “ability score.” It should be a structured diagnostic profile over prerequisite mastery, misconception risk, application readiness, fluency, and self-regulation. The curriculum should use the weakest required prerequisite as the main placement constraint, then adjust pace and review frequency according to fluency, misconceptions, and help-seeking behavior.

This is a product inference from the research, not a verbatim rule from any one source.

## 12. Open Questions

- How many prerequisite KCs should be included in the baseline by default for a new target?
- Should representation / tool familiarity be a mandatory dimension for all targets or only for domains with notation / code / diagrams?
- Should the rubric use a 0-3, 0-4, or 0-5 scale in the final product?
- Should the system require at least two evidence items per KC before assigning a stable baseline score?
- How aggressively should the system revise baseline scores after early curriculum interactions?
- Should response time thresholds be domain-specific or normalized by user history?

## 13. Sources

- [Cognitive Diagnostic Models and how they can be useful](https://files.eric.ed.gov/fulltext/ED639603.pdf)
- [Designing Adaptive, Diagnostic Math Assessments for Individuals With and Without Visual Disabilities](https://files.eric.ed.gov/fulltext/EJ1111408.pdf)
- [How to Optimize Student Learning Using Student Models That Adapt Rapidly to Individual Differences](https://files.eric.ed.gov/fulltext/ED629726.pdf)
- [Knowledge Tracing: A Survey](https://arxiv.org/abs/2201.06953)
- [The Predictiveness of PFA is Improved by Incorporating the Learner’s Correct Response Time Fluctuation](https://files.eric.ed.gov/fulltext/ED630884.pdf)
- [Modeling Hint-Taking Behavior and Knowledge State of Students with Multi-Task Learning](https://files.eric.ed.gov/fulltext/ED593119.pdf)
- [Evaluating the Design Features of an Intelligent Tutoring System for Advanced Mathematics Learning](https://arxiv.org/pdf/2412.17265)
- [Metacognitive Coaching for Learning with Adaptive Self-regulation](https://arxiv.org/html/2602.02457v1)

# Evaluation Benchmark Composition and Release Threshold

Status: done

## What to build

Freeze the evaluation benchmark composition for the learning agent and make the release gate executable so later regression tests can consume the same corpus definition, dimension criteria, and gate thresholds.

## Acceptance criteria

- [x] The benchmark composition is frozen as a fixed layered pack.
- [x] Sampling rules are explicit for each layer.
- [x] Each required dimension has a concrete acceptance criterion.
- [x] Release and regression thresholds are executable in code.
- [x] The benchmark pack can be reused directly in later regression tests.

## Frozen benchmark pack

### Layers

1. Offline rubric evaluation
2. Interactive tutoring evaluation
3. Workflow evaluation
4. Traceability evaluation
5. Longitudinal learning evaluation

### Core dimensions

- target clarification convergence
- baseline placement accuracy
- curriculum quality
- checkpoint effectiveness
- review retention
- memory usefulness
- source traceability
- detach / rollback correctness

### Guardrail dimension

- safety

## Implementation

- Added frozen benchmark layers, scenario ids, sampling rules, and acceptance criteria to `src/learning_agent/evaluation.py`.
- Added explicit release and regression gate checks to the evaluation harness.
- Added focused tests in `tests/test_evaluation_traceability.py` covering benchmark composition and gate behavior.

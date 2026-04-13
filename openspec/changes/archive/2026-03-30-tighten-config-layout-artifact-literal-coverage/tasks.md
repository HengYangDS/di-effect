# Tasks: Tighten config-layout artifact literal coverage

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-03-30

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays limited to proof-surface coverage for existing config-layout
  artifact-literal policy.
- [x] 0.2 Route the change through `proof-baseline` because the invariant is shared artifact-path
  defaults governance.
- [x] 0.3 Record the lightweight design note instead of widening checker ownership or behavior.

______________________________________________________________________

## Implementation

- [x] 1.1 Add regression tests for OpenSpec, handoff, agentic, compliance, and maintenance
  artifact-literal checks.
- [x] 1.2 Keep checker semantics unchanged apart from a local reporting section marker.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted `python -m pytest tests/unit/scripts/test_check_config_layout.py -q --no-cov`.
- [x] 2.2 Run `python -m scripts.run.run_policy --mode full` after the active OpenSpec delta lands.

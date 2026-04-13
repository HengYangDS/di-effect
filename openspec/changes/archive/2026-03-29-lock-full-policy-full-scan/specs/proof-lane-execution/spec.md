# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Full Policy Mode Preserves Governed Full-Scan Semantics

The repository MUST preserve repo-wide semantics when it runs
`python -m scripts.run.run_policy --mode full`; every governed proof-lane step whose normative
contract is repo-wide MUST execute with repo-wide scope and MUST NOT silently degrade to
changed-only semantics.

#### Scenario: module layout stays repo-wide in full policy mode

- GIVEN `python -m scripts.run.run_policy --mode full`
- AND module layout is part of the governed full proof lane
- WHEN the step command is materialized for execution
- THEN the step MUST execute without changed-only scope
- AND any required step-local override MUST be supplied by the policy runtime rather than by the
  operator
- AND the resulting evidence MUST reflect repo-wide execution semantics

#### Scenario: fast changed-only policy keeps explicit scoped behavior

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only`
- WHEN a diff-aware proof step is eligible for changed-only execution
- THEN the lane MAY pass changed-only arguments or env overrides to that step
- AND the scoped behavior MUST remain explicit in the lane contract

#### Scenario: direct module-layout invocation keeps its local ergonomic default

- GIVEN an operator runs `python -m scripts.checks.check_module_layout` directly
- WHEN no explicit `DI_EFFECT_MODULE_LAYOUT_FULL=1` override is set
- THEN the command MAY default to changed-only execution for local iteration
- AND that direct-command default MUST NOT redefine the semantics of `run_policy --mode full`

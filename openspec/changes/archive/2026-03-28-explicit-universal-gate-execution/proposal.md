# Proposal: Add explicit universal gate execution mode

## Why

`python -m scripts.run.run_universal_gate` currently compiles deterministic proof plans, writes
telemetry, and exits successfully when routing succeeds.

That is useful for observe and mirror phases, but it leaves one practical gap:

- the compiled plan knows which proof leaves should run earliest; yet
- an operator or controlled local caller still has to manually re-run those proof leaves to get a
  real fast-fail outcome.

The repository already has the right proof leaves. What is missing is a thin, explicit execution
surface that can delegate to those existing commands without changing the default observe behavior.

______________________________________________________________________

## What Changes

- add an explicit `--execute` mode to `python -m scripts.run.run_universal_gate`
- keep default invocation observe-only
- execute selected proof-set commands in deterministic plan order when `--execute` is set
- fail fast on the first non-zero proof command and retain per-proof execution telemetry

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: primary invariant=how compiled proof plans become executable fast-fail
  lanes; change=run_universal_gate --execute delegates the selected proof-set commands in plan
  order while plain run_universal_gate remains observe-only; facet:lifecycle=validation;
  facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- [openspec/specs/proof-lane-execution/spec.md](../../../specs/proof-lane-execution/spec.md)
- [scripts/run/run_universal_gate.py](../../../../scripts/run/run_universal_gate.py)
- [tests/unit/scripts/test_run_universal_gate.py](../../../../tests/unit/scripts/test_run_universal_gate.py)

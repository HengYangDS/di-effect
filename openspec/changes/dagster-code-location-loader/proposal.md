# Proposal

## Why

The examples' Dagster code location, `examples/data_platform/stacks/dagster/repository.py`, does not
load the way its docstring says a workspace loads it. The module binds three `Definitions` objects
at module scope: the quant daily projection, the hot path projection and the merged `defs`. When a
workspace names the module or its file without an attribute, Dagster looks for the module's one
`Definitions` object and, finding more than one, refuses the module with
`DagsterInvariantViolationError`. `dagster definitions validate` and a daemon that reads such a
workspace stop there; only a workspace that names `attribute: defs` loads the module.

The defect passed the proof because both tests that cover the module bypass Dagster's loader: the
stack test replaces the projections with doubles, and the integration test imports the module and
validates its `defs` object, which Dagster accepts. The archive lake's week of runs met the refusal
on its first load.

## What Changes

- The code location binds one `Definitions` object at module scope, `defs`; the projections it
  merges are built inside a private function.
- An integration test asks Dagster's own command, `dagster definitions validate`, to load the module
  as a code location without an attribute, so a module that Dagster refuses to load fails the proof.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: the requirement that a Dagster projection loads in Dagster also requires the
  examples' code location to load through Dagster's own loader without naming an attribute, and the
  proof to load it that way.

## Impact

- `examples/data_platform/stacks/dagster/repository.py`: the two intermediate definitions move into a
  private function; `defs` keeps its name and contents.
- `tests/integration/examples/test_dagster_code_location.py`: one test added.
- No package code, public API or dependency changes. Breaking changes: none; a workspace that names
  `attribute: defs` keeps working.
- Out of scope: the archive lake's week of runs, which loads a snapshot of the previous commit with
  `attribute: defs`, and the other providers' code locations.

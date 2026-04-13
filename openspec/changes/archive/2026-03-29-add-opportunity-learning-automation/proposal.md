# Proposal: Add Opportunity Learning Automation

______________________________________________________________________

## Why

The unattended maintenance lane now tunes both skill and refactor opportunities, captures refactor causality evidence, and routes temporal learning through one bundle runner. The code is already in place, so the OpenSpec change needs to record the owning behavior and keep the proof lane contract explicit.

______________________________________________________________________

## What Changes

In scope:

- Define the proof-lane contract for bundled skill/refactor opportunity learning.
- Record that autonomous evolve writes refactor causality evidence alongside skill causality evidence.
- Record that temporal learning invokes the shared bundle runner instead of a single tune command.

Out of scope:

- New capability creation outside the existing proof-lane execution surface.
- Archiving this change or merging delta text into the live spec in this commit.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=opportunity learning now bundles skill and refactor tuning,
  refactor sync preparation, and refactor causality evidence in the unattended proof lane;
  facet:lifecycle=runtime,validation; facet:surface=cli; facet:execution=host;
  facet:consumer=agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/maintenance/autonomous_evolve.py`
  - `scripts/maintenance/autonomous_evolve_runtime.py`
  - `scripts/maintenance/autonomous_evolve_refactor_causality.py`
  - `scripts/maintenance/run_opportunity_learning_tune.py`
  - `scripts/maintenance/manage_temporal_schedules.py`
  - `tests/unit/scripts/test_autonomous_evolve.py`
  - `tests/unit/scripts/test_manage_temporal_schedules.py`
  - `tests/unit/scripts/test_run_opportunity_learning_tune.py`

- Interfaces, migrations, or operational risks:

  - Shared artifact-path defaults retain compatibility access for existing callers while the proof lane adopts the bundled runner and refactor evidence outputs.

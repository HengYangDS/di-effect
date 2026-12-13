# Proposal: Bind Data-Platform To The Tests Its Capability Pack Already Passes

## Why

`openspec/specs/data-platform/spec.md` states twelve requirements over twenty-five scenarios, none
bound: no scenario carries an `- Acceptance:` line, and `data-platform` is not in `BOUND`. Most
scenarios are observed by existing tests — CDC fusion, the DolphinDB script inputs, the target
architecture and topology records, quality built-ins and KS drift, the package registries, connector
semantics — but the spec cannot be refused by any of them, so a clause can lose its assertion and
the proof stays green.

Five scenarios are weaker than their tests or have none. No test recovers a zipper state at a
timestamp. No test makes a DolphinDB source whose script returns no value fail. The topology
payload's evidence refs are produced but not asserted. The blueprint's statement that it is a
target design, and its table pairing each target with today's code and the missing surface, are not
guarded by a test. The guides' description of the quality engines as optional is not guarded
either.

## What Changes

- All twenty-five scenarios gain an `- Acceptance:` line naming the test or tests that falsify them;
  every requirement keeps its text unchanged.
- **ADD** six tests:
  - the state at a timestamp is recovered from the zipper rows' half-open valid windows;
  - a DolphinDB source whose script returns no value fails naming the missing result;
  - the post-LTS target boundary payload names the repo-owned spec and architecture as evidence
    before any vendor centre;
  - the blueprint states it is a target design and not current support;
  - the blueprint pairs each target element with the code that exists today and the surface that is
    missing;
  - the guides describe Great Expectations and dbt as optional integrations.
- **MODIFY** `test_quant_platform_target_selects_primary_planes` to assert the Polars and Ray
  compute roles and the DolphinDB membrane's archive/replay fallback.
- Add `data-platform` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: every scenario gains an acceptance line naming its tests; no requirement text or
  scenario changes.

## Impact

- `openspec/specs/data-platform/spec.md`: twenty-five acceptance lines, no text change.
- `tests/unit/di_effect_data/cdc/state/test_zipper.py`: one test added.
- `tests/unit/di_effect_data/io/connectors/database/test_dolphindb.py`: one test added.
- `tests/unit/di_effect_data/platform/test_target_topology_boundary.py`: one test added.
- `tests/unit/di_effect_data/platform/test_target_architecture.py`: one test strengthened.
- `tests/unit/repository/test_data_platform_claims.py`: a new module with three documentation-claim
  tests.
- `tests/unit/repository/test_spec_acceptance.py`: one entry added to `BOUND`.

Out of scope: changing the export, the zipper, the connectors, the platform records or the guides;
the new tests observe behaviour that exists and would fail if it changed.

# Examples README Contract Push Fix

## Summary

Align `examples/README.md` with the existing root guidance document contract so strict changed tests
can validate the pending maintainer push.

## Why

- The branch publication changed-test lane evaluates root-specific README contracts.
- `examples/README.md` still explained the correct example topology, but it did not expose the
  `Subject Map`, `Core`, `Pipeline DSL`, and `Data Platform` headings declared by
  `docs/_meta/contracts.toml`.
- The live `document-lifecycle` spec already requires this structure, so the fix should update the
  document rather than changing the contract.

## What Changes

- Move the run commands before the subject map to match the declared heading order.
- Rename the topology explanation to `Subject Map`.
- Split the examples subject descriptions under `Core`, `Pipeline DSL`, and `Data Platform`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=examples-root-readme-contract; reuse=reuse; change=examples root
  README structure now satisfies the existing root guidance contract during strict push proof;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- The root-specific entrypoint document contract test can pass for `examples/README.md`.
- No generated catalog content or example runtime behavior changes.

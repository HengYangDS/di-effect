# Proposal: hot-path-proof-pack-test-annotations

---

## Why

Native hot-path proof-pack contract tests define reusable helper records for the proof-pack
validation surface. Strict quality gates require those helpers to carry explicit return types so the
tests remain part of the Python 3.12 typed proof lane instead of becoming an untyped exception.

## What Changes

In scope:

- Add explicit return types to the native hot-path proof-pack test helpers.
- Keep the helper return types tied to the canonical proof-pack and carrier-decision records.
- Record the data-platform proof-pack testing expectation in OpenSpec.

Out of scope:

- Changing proof-pack runtime behavior.
- Changing carrier decision semantics.
- Adding a new proof-pack capability.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `data-platform`: subject=hot-path-proof-pack-test-annotations; reuse=extend; change=native
  hot-path proof-pack contract tests must preserve explicit typed helper boundaries;
  facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local

## Impact

- Affected code/tests:

  - Path:

    ```text
    tests/unit/di_effect_contracts/test_hot_path_proof_pack.py
    ```

- Affected spec:

  - Path:

    ```text
    openspec/specs/data-platform/spec.md
    ```

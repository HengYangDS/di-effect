# Proposal: examples-package-root-resolution-20260606

---

## Why

Full policy `ty` runs resolve orchestrator tooling modules that import repo-owned example
projections. The repository already treats `examples/` as a governed first-party root, but the root
itself was missing a declaration-only `__init__.py`. In environments that contain an unrelated
third-party `examples` package, type and import resolution can bind that external package before the
repo-owned example modules, making valid `examples.data_platform...` imports look unresolved.

## What Changes

In scope:

- Add a declaration-only `examples/__init__.py` so repo examples are a concrete first-party package
  root.
- Add focused tests that assert the `examples` package resolves to the repository root and that
  data-platform projection modules remain importable.
- Clarify the examples topology spec so the semantic examples root also owns import resolution.

Out of scope:

- Adding forwarding projection shells or alias modules.
- Renaming data-platform projection modules.
- Changing orchestration adapter behavior.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-package-root-resolution; reuse=extend;
  change=examples semantic topology declares a first-party package root so tooling import resolution
  cannot bind external `examples` packages first; facet:lifecycle=validation; facet:surface=schema;
  facet:authority=repo-local

## Impact

- Affected code/tests:

  - Paths:

    ```text
    examples/__init__.py
    tests/unit/examples/test_examples_package_root.py
    ```

- Affected spec:

  - Path:

    ```text
    openspec/specs/repo-ontology-governance/spec.md
    ```

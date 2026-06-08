# Proposal: Data-Platform Support Topology

---

## Why

`examples/data_platform/feature_store/` still used non-private support directories named `model/`,
`runtime/`, and `workflow/`. They are implementation support for one public entrypoint, but their
physical names look like public example leaves and weaken the examples topology contract.

This change compacts that leaf so public lookup stays at `feature_store/reference_pipeline.py` and
support code is clearly private.

---

## What Changes

In scope:

- Rename `feature_store/model`, `feature_store/runtime`, and `feature_store/workflow` to private
  support packages.
- Update imports inside the feature-store example.
- Add executable tests that reject non-private support package directories under data-platform
  leaves, while preserving known public grouping directories and external profile fixtures.
- Extend repo ontology governance with the data-platform support-package invariant.

Out of scope:

- Changing feature-store payload behavior.
- Moving data-platform public entrypoints between leaves.
- Changing provider or serving support claims.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=data-platform-example-support-topology; reuse=extend;
  change=data-platform leaf support packages must use private package names unless explicitly
  modeled as public entrypoint groups or fixture roots; facet:lifecycle=implementation;
  facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `examples/data_platform/feature_store/**`
  - `tests/integration/examples/test_examples_index.py`
  - `openspec/specs/repo-ontology-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - Public module `examples.data_platform.feature_store.reference_pipeline` remains unchanged.
  - Private imports move to underscore-prefixed support packages.

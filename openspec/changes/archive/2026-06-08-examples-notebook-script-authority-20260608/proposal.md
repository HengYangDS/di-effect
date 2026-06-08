# Proposal: Examples Notebook Script Authority

---

## Why

Cataloged notebooks are interactive references, but the catalog does not identify which executable
Python example owns the durable proof for each notebook subject. That leaves notebooks able to drift
as isolated tutorials.

---

## What Changes

In scope:

- Add an executable reference path to each `NOTEBOOK_CATALOG` record.
- Require each notebook reference path to resolve to a cataloged public Python example with the same
  subject and semantic leaf.
- Keep notebook paths disjoint from `PUBLIC_EXAMPLE_PATHS` so notebooks remain outside workflow
  proof sweeps.

Out of scope:

- Executing notebooks in repository workflows.
- Generating notebooks from Python source.
- Changing example workflow selection.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-notebook-authority; reuse=extend;
  change=cataloged notebooks must declare a cataloged executable Python example as their authority
  reference while staying outside workflow proof sweeps; facet:lifecycle=validation;
  facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_catalog.py`
  - `tests/integration/examples/test_examples_index.py`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - Notebook proof status remains interactive reference only.

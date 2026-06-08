# Proposal: Examples Notebook Static Governance

---

## Why

The `hello_di.ipynb` cleanup fixed concrete drift, but the same drift can return unless notebook
source text is governed by tests. Cataloged notebooks need static checks for private implementation
access, noncanonical imports, local install hints, and ordered troubleshooting structure.

---

## What Changes

In scope:

- Add forbidden notebook source terms for private injector state, noncanonical injector imports, and
  local editable-install hints.
- Add a targeted `hello_di.ipynb` quickstart contract test for canonical DI import, executable
  authority reference, and ordered troubleshooting headings.
- Remove stale local install hints from other cataloged notebooks so the new rule has no exception
  budget.

Out of scope:

- Notebook execution as a workflow proof gate.
- Broad rewrite of the Result or Pipeline notebooks.
- New generated notebook source.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-notebook-governance; reuse=extend; change=tracked
  notebook source must reject private implementation state, noncanonical imports, stale local
  install hints, and misordered hello DI troubleshooting sections; facet:lifecycle=validation;
  facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected notebooks:

  - `examples/core/notebooks/quickstart/result_patterns.ipynb`
  - `examples/pipeline_dsl/notebooks/quickstart/first_pipeline.ipynb`

- Affected proof:

  - `tests/integration/examples/test_examples_index.py`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - Notebook proof status remains static and catalog-bound.

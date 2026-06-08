# Design: Examples Notebook Script Authority

## Decision

Extend `NotebookCatalogEntry` with `reference_example_path`, pointing to a cataloged public Python
example that owns executable proof for the notebook's subject and leaf.

## Rationale

The existing notebook boundary is correct: notebooks are interactive source, not proof gates.
However, cataloging only the notebook path leaves no machine-checkable link from interactive
teaching material to executable owner truth. A catalog field is the smallest owner-local extension.

## Reuse Decision

Extend `example_catalog.py` and the existing examples integration tests. Do not add a notebook
execution runner, generated notebook source, or a second catalog.

## Boundaries

- `reference_example_path` MUST point at `EXAMPLE_CATALOG`.
- Notebook paths MUST remain disjoint from public executable example paths.
- Workflow selection remains owned by `EXAMPLE_CATALOG`, not by notebooks.

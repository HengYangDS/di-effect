# Proposal: Examples Notebook Syntax Governance

---

## Why

Notebook content governance now checks current wording, outputs, and authority references, but a
cataloged notebook can still drift into notebook-only syntax such as magic or shell cells. That lets
the interactive surface diverge from plain Python examples before workflow proof notices anything.

---

## What Changes

In scope:

- Add a static examples test that parses every cataloged notebook code cell with `ast.parse`.
- Reject notebook magic and shell cell lines by prefix before they become public quickstart
  guidance.
- Keep notebooks as interactive references rather than workflow proof entrypoints.

Out of scope:

- Executing notebooks in the workflow sweep.
- Adding Jupyter, nbconvert, or kernel runtime dependencies.
- Rewriting notebook content beyond what the static gate requires.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-notebook-syntax; reuse=extend; change=cataloged
  notebook code cells must stay static Python without magic or shell syntax;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected proof:

  - `tests/integration/examples/test_examples_index.py`

- Affected examples:

  - Cataloged notebooks listed by `NOTEBOOK_CATALOG`.

- Interfaces, migrations, or operational risks:

  - No public API change.
  - No new runtime dependency.

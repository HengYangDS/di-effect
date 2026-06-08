# Proposal: Examples Hello DI Notebook Content

---

## Why

The current notebook still carries stale quickstart guidance, private injector introspection, and
misordered troubleshooting sections. That makes the first interactive DI entrypoint weaker than the
cataloged Python examples it is supposed to introduce.

---

## What Changes

In scope:

- Rewrite `examples/core/notebooks/quickstart/hello_di.ipynb` around the current
  `Database -> Repository -> Service` dependency chain.
- Use canonical `Injector` and `Inject` imports without reading injector private state.
- Reorder common error sections so missing registration, annotation mismatch, and cycles appear in
  the same order as the surrounding narrative.
- Keep tracked outputs and execution counts empty.

Out of scope:

- Adding notebook execution to workflow proof sweeps.
- Changing the Python DI examples.
- Adding a generated notebook projection surface.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-notebooks; reuse=extend; change=hello DI notebook
  content must use current DI imports, avoid private injector state, and preserve output-free
  interactive reference status; facet:lifecycle=implementation; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected notebook:

  - `examples/core/notebooks/quickstart/hello_di.ipynb`

- Affected proof:

  - `tests/integration/examples/test_examples_index.py`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - No notebook is added to workflow proof sweeps.

# Proposal: Examples Remaining Notebook Content

---

## Why

The remaining cataloged notebooks still lag behind their executable authority examples. They should
serve as interactive references for the current examples surface, not as older tutorial copies that
teach removed imports, retired runtime context, or incomplete runner inputs.

---

## What Changes

In scope:

- Rewrite the result patterns notebook around `di_effect_core.result.outcomes` and the current
  `Result` helper methods.
- Rewrite the first pipeline notebook around canonical `Param`, `pipeline`, `step`, and
  `run_pipeline_locally` usage.
- Rewrite the runtime patterns notebook around `PipelineSpec`, `compile_pipeline`, and
  `DEFAULT_PIPELINE_RUNNER`.
- Add notebook content governance that requires cataloged notebooks to mention their executable
  reference examples and current authority idioms.

Out of scope:

- Promoting notebooks into workflow proof sweeps.
- Adding notebook outputs, execution counts, or generated notebook artifacts.
- Changing the executable Python examples that already own proof authority.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-notebook-content; reuse=extend; change=remaining
  cataloged notebooks must align with their executable authority examples and current public API
  idioms while remaining output-free interactive references; facet:lifecycle=implementation;
  facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected notebooks:

  - `examples/core/notebooks/quickstart/result_patterns.ipynb`
  - `examples/pipeline_dsl/notebooks/quickstart/first_pipeline.ipynb`
  - `examples/pipeline_dsl/notebooks/quickstart/runtime_patterns.ipynb`

- Affected proof:

  - `tests/integration/examples/test_examples_index.py`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - No notebook execution gate is introduced.

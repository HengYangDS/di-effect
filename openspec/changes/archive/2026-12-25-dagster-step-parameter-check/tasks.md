# Tasks

## 1. Refusal at build time

- [x] 1.1 Add the compute-step parameter check to the Dagster job build. Done when building a
      Dagster job or definitions for a compute step whose callable cannot take its compiled
      inputs positionally raises `ValueError` naming the step, while an extra defaulted
      parameter or variable positional arguments are accepted and source and sink steps are not
      checked.
- [x] 1.2 Give the archive, research and hot-path example steps a parameter for their input.
      Done when the examples' Dagster code location still builds and loads.

## 2. Tests and specification

- [x] 2.1 Cover the refusal and the accepted forms in
      `tests/unit/di_effect_orchestration/test_dagster_adapter.py`. Done when the new tests and
      the existing Dagster adapter and export-run tests pass.
- [x] 2.2 Add the `pipeline-ir` requirement with its scenarios and acceptance lines. Done when
      `openspec validate dagster-step-parameter-check --strict` passes and
      `tests/unit/repository/test_spec_acceptance.py` passes.

## 3. Verification

- [x] 3.1 Run the orchestration and example tests, the repository checks and the formatter.
      Done when every run passes.

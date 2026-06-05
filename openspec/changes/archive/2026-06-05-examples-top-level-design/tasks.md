# Tasks: examples-top-level-design

---

## Status

- State: archived
- Progress: 13/13 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Inspect current examples topology, references, tests, and tracked `examples/var` artifact.
- [x] 0.2 Read Tao, agent rules, repo layout, taxonomy governance, artifact policy, and
  data-platform
  spec constraints.
- [x] 0.3 Define the canonical top-level examples topology in OpenSpec proposal/design/spec deltas.

---

## Implementation

- [x] 1.1 Move examples into `core/`, `pipeline_dsl/`, and `data_platform/` semantic roots.
- [x] 1.2 Remove `solutions/`, `learning/`, `fixtures/`, `_support/`, `production/`, and tracked
  `examples/var` residue.
- [x] 1.3 Update Python imports, workflow command defaults, orchestration projections, and tests to
  use canonical modules directly.
- [x] 1.4 Rewrite examples README/index/reference guidance around the new topology.
- [x] 1.5 Update docs and generated guidance that reference moved example paths.
- [x] 1.6 Update format-selection policy and docs to reject `examples/var/artifacts/`.

---

## Validation

- [x] 2.1 Run focused example and data-platform tests.
- [x] 2.2 Run OpenSpec validation/completeness checks.
- [x] 2.3 Run focused format-selection and pipeline-spec tests.
- [x] 2.4 Run focused lint/import checks for touched examples and tooling files.

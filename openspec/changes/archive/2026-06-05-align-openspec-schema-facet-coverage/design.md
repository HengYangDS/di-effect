# Design: align-openspec-schema-facet-coverage

---

## Context

The dynamic facet coverage policy is already tracked in
`.config/tooling/repo/openspec_dynamic_facets.toml`, and active proposal validation already enforces
that policy. The remaining gap is instruction drift in `openspec/config.yaml` and the custom
`di-effect-spec-driven` schema instructions.

---

## Decisions

1. Keep `.config/tooling/repo/openspec_dynamic_facets.toml` as the only coverage-policy SSOT.
1. Treat OpenSpec project configuration and schema instructions as projections of that policy.
1. Keep the proposal parser behavior unchanged; only its docstring stops describing active facet
   metadata as optional.
1. Extend existing real-file authoring surface tests instead of adding a separate schema registry
   checker.

---

## Validation Plan

- Run focused authoring-surface and proposal-contract unit tests.
- Run OpenSpec change completeness, spec delta, live spec, artifact path, taxonomy, and official
  validation gates.
- Let commit hooks run prose, module layout, and scoped policy checks.

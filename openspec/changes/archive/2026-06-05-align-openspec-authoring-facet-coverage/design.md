# Design: align-openspec-authoring-facet-coverage

---

## Context

The tracked dynamic facet registry already owns coverage policy in
`.config/tooling/repo/openspec_dynamic_facets.toml`, and active proposal validation already consumes
that policy. The remaining gap is the authoring surface: guidance and templates still imply that
facet metadata is optional for active proposals.

---

## Decisions

1. Keep the dynamic facet registry as the only mutable coverage-policy SSOT.
1. Update README and template prose as projections of that policy rather than as a new registry.
1. Keep archived history compatibility explicit: old omitted facets can remain readable, while
   active proposal bullets must satisfy the tracked policy.
1. Use a real-file unit test to guard the authoring surfaces because the regression is documentation
   and template drift, not parser behavior.

---

## Validation Plan

- Run focused real-file authoring-surface tests.
- Run OpenSpec change completeness, spec delta, live spec, taxonomy, and official validation gates.
- Run Markdown/prose and diff hygiene checks through commit hooks.

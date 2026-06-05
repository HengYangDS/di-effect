# Design: clarify-authority-coverage-group-wording

---

## Context

The dynamic facet coverage policy stores authority coverage as a group of accepted axes. The
validator treats the group as an at-least-one choice set. Authoring prose should use the same
language so contributors do not interpret the rule as exact-one authority axis coverage.

---

## Goals / Non-Goals

**Goals:**

- Make OpenSpec authoring guidance say "at least one authority coverage axis."
- Add a regression test for the wording.
- Keep `.config/tooling/repo/openspec_dynamic_facets.toml` as the SSOT.

**Non-Goals:**

- Modify dynamic facet coverage policy.
- Modify validator behavior.
- Add a new authoring registry.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official validate and archive commands remain lifecycle authority.

- Repo-local extensions retained:

  - Repo-local dynamic facet coverage policy remains under `.config/tooling/repo`.

- Rejected parallel workflow:

  - Exact-one authoring guidance is rejected because it conflicts with the tracked group semantics.

---

## Decisions

- Normalize authoring guidance to "at least one authority coverage axis."
- Keep examples using `facet:authority` as one valid representative while listing all accepted
  authority coverage axes.

---

## Risks / Trade-offs

- Low risk: wording and test guard only.

---

## Migration Plan

- Update authoring guidance, live scenarios, and regression tests in one archived change.

---

## Open Questions

- None.

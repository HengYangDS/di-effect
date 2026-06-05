# Design: derive-authoring-facet-policy-tests

---

## Context

`.config/tooling/repo/openspec_dynamic_facets.toml` owns dynamic facet axes and coverage policy. The
authoring-surface regression test still duplicated coverage tokens directly and allowed any one
authority coverage axis to satisfy projection. That made the test weaker than the policy it was
guarding.

---

## Goals / Non-Goals

**Goals:**

- Read the tracked coverage policy in the authoring-surface regression test.
- Verify every required axis and every accepted authority coverage axis appears in each authoring
  surface.
- Keep dynamic facet policy ownership in one registry.

**Non-Goals:**

- Modify dynamic facet policy contents.
- Modify proposal parsing or validation.
- Add a new authoring registry.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official validate and archive commands remain lifecycle authority.

- Repo-local extensions retained:

  - The dynamic facet registry remains the repo-local SSOT for coverage policy.

- Rejected parallel workflow:

  - Test-local coverage constants are rejected because they duplicate the policy and can drift.

---

## Decisions

- The test derives `facet:<axis>` tokens from `load_dynamic_facet_coverage_policy()`.
- The test requires all axes in authority coverage groups to appear in authoring surfaces,
  preserving the documented choice set even though active proposals need only declare one axis from
  the group.

---

## Risks / Trade-offs

- Low risk: this tightens tests around existing authoring prose and does not change runtime
  behavior.

---

## Migration Plan

- Update the regression test and live OpenSpec scenarios in one archived change.

---

## Open Questions

- None.

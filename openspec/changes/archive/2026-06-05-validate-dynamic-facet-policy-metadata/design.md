# Design: validate-dynamic-facet-policy-metadata

---

## Context

The dynamic facet policy SSOT is `.config/tooling/repo/openspec_dynamic_facets.toml`. The file
contains `[meta]`, `[coverage]`, and `[axes.*]` tables, while the loader previously exposed only
axis and coverage models.

---

## Goals / Non-Goals

**Goals:**

- Treat `[meta]` as first-class policy identity instead of passive TOML decoration.
- Validate metadata before any dynamic facet coverage consumer accepts the registry.
- Keep metadata, axes, and coverage in one tracked policy file.

**Non-Goals:**

- Change dynamic facet vocabulary or coverage policy.
- Add a second registry, generated alias, or compatibility wrapper.
- Broaden this work outside SDD/OpenSpec governance.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change proposal, delta spec, validation, and archive lifecycle.

- Repo-local extensions retained:

  - The dynamic facet policy TOML and repository validators that project facet coverage into
    proposals, capability profiles, and routing evidence.

- Rejected parallel workflow:

  - A separate metadata registry is rejected because policy identity must version the same dynamic
    facet contract that declares axes and coverage.

---

## Decisions

- Add `DynamicFacetPolicyMetadata` next to the existing dynamic facet axis and coverage models so
  one loader module owns the policy shape.
- Normalize and validate metadata inside the shared validated policy load path, before axis and
  coverage results are returned.
- Accept only positive integer `version`, `active` `status`, and ISO date-form `updated` metadata
  for the current registry contract.
- Keep existing public axis and coverage loader names stable, and add only a direct metadata loader.

---

## Risks / Trade-offs

- Stricter loading can expose malformed local override files earlier; the failure is intentional and
  includes the offending metadata field.
- The status vocabulary starts with only `active`; deferred lifecycle states should be added through
  future OpenSpec changes when their semantics are real.

---

## Migration Plan

- No data migration is required because the tracked policy already declares valid `[meta]` fields.
- Archive this change with `--skip-specs` after live specs are manually synchronized.

---

## Open Questions

- None.

# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0095 in the record form. Done when it records the native owner projections
      (Kubernetes namespace, OpenMetadata team, DolphinDB group), the team slug and native
      naming, the mapped DolphinDB privileges, the boundary and the out-of-scope items, carries
      decision id DR-0095, status accepted, date 2026-12-28 and five sections.

## 2. Kit projection

- [x] 2.1 Add `di_effect_governance.policy.native_owners` with `team_slug`,
      `kubernetes_namespaces`, `openmetadata_teams` and `dolphindb_group_grants`. Done when a
      policy list projects to one namespaced declaration per team and owner and invalid slugs
      are refused.
- [x] 2.2 Add the unmapped-action report to the DolphinDB projection. Done when `read` and
      `write` map to `TABLE_READ` and `TABLE_WRITE`, the other actions are listed as unmapped
      and the resource is kept unchanged.

## 3. Tests

- [x] 3.1 Add the acceptance tests named in the spec delta. Done when they pass.

## 4. Documentation

- [x] 4.1 Update the governance guide with the native owner projections. Done when it states
      the three projections, the native names and the mapped privileges.

## 5. Checks

- [x] 5.1 Run OpenSpec validation, Ruff, the type check and the governance tests. Done when all
      pass.

## 6. Review fixes

- [x] 6.1 Close the independent review findings. Done when the Kubernetes team string is in
      `metadata.annotations` (a label value refuses free text), the DolphinDB group name limit
      is measured and the slug maximum is 22, the projections themselves refuse an invalid
      team, the tests avoid subscripting an object, and DR-0095 no longer attributes to
      DR-0087 a rule it does not state.

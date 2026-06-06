## ADDED Requirements

### Requirement: Policy Check CLI Surface Inventory Covers Public Helpers

Policy check CLI proof MUST keep every public module under the policy check CLI tree represented in
the canonical surface inventory, including helper modules that support command-plane check leaves
but are not direct policy-file-backed registry entries.

#### Scenario: public helper under policy check CLI tree is inventoried

- GIVEN a public helper module exists under
  `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/`
- AND the helper is not an `__init__.py` package boundary
- WHEN the surface-registry projection and surface-migration closure tests run
- THEN the helper path MUST appear in `TRACKED_CANONICAL_SURFACE_SOURCE_PATHS`
- AND maintainers MUST register the helper through the canonical surface registry rather than hiding
  it behind a forwarding wrapper or deleting the closure proof.

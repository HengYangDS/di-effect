# Design: Surface Registry Retired Command Markers

---

## Context

`residue-boundary` is a command-plane check leaf. Its retired command marker regular expressions
live in a separate helper module so the marker set can be reused without growing the command module.
The helper resides below `repo/policy/checks/cli/`, so the migration closure tests correctly treat
it as a package-owned public policy check CLI surface.

## Decision

Register the helper in `_TRACKED_NON_POLICY_CHECK_CLI_MODULES`. That registry is the existing home
for public policy check CLI modules that are canonical surfaces but are not derived from
`policy_surfaces.py` policy-file entries.

This preserves the current authority split:

- command-plane registry owns the executable `residue-boundary` leaf;
- `policy_surfaces.py` owns policy-file-backed check/module surfaces;
- `_TRACKED_NON_POLICY_CHECK_CLI_MODULES` owns public helper or command-adjacent CLI modules that
  need canonical inventory coverage without inventing a policy TOML owner.

## Proof

The focused proof is the existing closure pair:

- `tests/unit/di_effect_tooling/repo/runtime/surface_registry/test_projection.py`
- `tests/unit/di_effect_tooling/repo/policy/checks/test_surface_migration_closure.py`

These tests already fail when a public policy check CLI module is missing from
`TRACKED_CANONICAL_SURFACE_SOURCE_PATHS`.

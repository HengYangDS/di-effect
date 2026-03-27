# Repo Meta Control Plane

- **Last Updated**: 2026-03-27
- **Status**: Active

This directory is the repo-wide ontology and projection control plane.

It does not replace:

- `openspec/` as live capability and change truth,
- `docs/_meta/` as the documentation-domain control plane,
- `rules/` as stable operational entrypoints,
- or `var/` as runtime state and evidence.

---

## Axioms

1. One invariant, one owner, many derived projections.
1. Paths are storage coordinates, not canonical identity.
1. `layer` is reserved for the accepted `di-effect-core` semantic layers.
1. Generated views do not own truth.

---

## Canonical Files

- [`asset_kinds.toml`](asset_kinds.toml): canonical asset taxonomy and ID prefixes.
- [`relation_types.toml`](relation_types.toml): canonical relation vocabulary.
- [`surface_roles.toml`](surface_roles.toml): top-level and key subroot plane mapping.
- [`projection_contracts.toml`](projection_contracts.toml): rules for building downstream
  catalogs, diagrams, and reports.

---

## Operating Rule

Keep this directory thin.

- Canonical truth should stay local to the best owner surface.
- This directory should describe ontology and projection contracts, not become a giant central graph dump.
- Domain-local control planes remain valid inside their own scope.

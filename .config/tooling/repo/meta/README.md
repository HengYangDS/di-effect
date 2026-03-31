# Repo Meta Control Plane

- **Last Updated**: 2026-03-27
- **Status**: Active

This directory is the repo-wide ontology and projection control plane described in
[ADR-038](../../../../docs/adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md).

It does not replace:

- [`openspec/`](../../../../openspec/) as live capability and change truth,
- [`docs/_meta/`](../../../../docs/_meta/) as the documentation-domain control plane,
- [`rules/`](../../../../rules/) as stable operational entrypoints,
- or `var/` as runtime state and evidence.

---

## Axioms

1. One invariant, one owner, many derived projections.
1. Paths are storage coordinates, not canonical identity.
1. `layer` is reserved for the accepted
   [di-effect-core](../../../../packages/di-effect-core/README.md) semantic layers defined in
   [ADR-002](../../../../docs/adr/accepted/adr-002-effect-five-layer.md).
1. Generated views do not own truth.

---

## Canonical Files

- [`asset_kinds.toml`](asset_kinds.toml): canonical asset taxonomy and ID prefixes.
- [`relation_types.toml`](relation_types.toml): canonical relation vocabulary.
- [`surface_roles.toml`](surface_roles.toml): top-level and key subroot plane mapping.
- [`projection_contracts.toml`](projection_contracts.toml): rules for building downstream
  catalogs, diagrams, and reports.
- [`principles.toml`](principles.toml): compiled principle registry with owner, proof, and telemetry
  closure. Declared mature-tool backends are enforced by evidence or central timed exception.
- [`vocabulary.toml`](vocabulary.toml): canonical terminology and translation anchors for semantic
  fidelity.

---

## Operating Rule

Keep this directory thin.

- Canonical truth should stay local to the best owner surface.
- This directory should describe ontology and projection contracts, not become a giant central graph dump.
- Domain-local control planes remain valid inside their own scope.

# Repo Meta Control Plane

- **Last Updated**: 2026-04-01
- **Status**: Active

This directory is the repo-wide ontology and projection control plane described in
[ADR-038][decision-adr-038-repo-ontology-and-projection-control-plane].

It does not replace:

- [`openspec/`](../../../../openspec) as live capability and change truth,
- [`docs/_meta/`](../../../../docs/_meta) as the documentation-domain control plane,
- [`rules/`](../../../../rules) as stable operational entrypoints,
- or `var/` as runtime state and evidence.

---

## Axioms

1. One invariant, one owner surface, many subordinate realizations and derived projections.
1. Paths are storage coordinates, not canonical identity.
1. `layer` is reserved for the accepted
   [di-effect-core](../../../../packages/di-effect-core/README.md) semantic layers defined in
   [ADR-002](../../../../docs/decisions/adr/accepted/adr-002-effect-five-layer.md).
1. Generated views do not own truth.

---

## Canonical Files

- [`asset_kinds.toml`](asset_kinds.toml): canonical asset taxonomy and ID prefixes.
- [`relation_types.toml`](relation_types.toml): canonical relation vocabulary.
- [`surface_roles.toml`](surface_roles.toml): surface plane mapping plus typed coverage taxonomy and
  per-surface coverage contracts.
- [`projection_contracts.toml`](projection_contracts.toml): rules for building downstream catalogs,
  diagrams, and reports.
- [`authority_contracts.toml`](authority_contracts.toml): governed subject to canonical owner,
  subordinate realization, and derived-only path contracts.
- [`principles.toml`](principles.toml): compiled principle registry with owner, proof, and telemetry
  closure. Declared mature-tool backends are enforced by evidence or central timed exception.
- [`vocabulary.toml`](vocabulary.toml): canonical terminology and translation anchors for semantic
  fidelity.

---

## Operating Rule

Keep this directory thin.

- Canonical truth should stay local to the best owner surface.
- If a governed subject already has an authority contract, converge through its `owner_path` instead
  of adding a second canonical catalog or parallel owner shell.
- This directory should describe ontology and projection contracts, not become a giant central graph
  dump.
- Domain-local control planes remain valid inside their own scope.

[decision-adr-038-repo-ontology-and-projection-control-plane]: ../../../../docs/decisions/adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md

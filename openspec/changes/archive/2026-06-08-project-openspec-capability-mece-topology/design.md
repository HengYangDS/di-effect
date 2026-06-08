# Design: OpenSpec Capability MECE Topology

---

## Context

Capability-local `capability.toml` files are the SSOT for profile-level routing context. The
validator already checks profile existence, family alignment, owner tuple uniqueness, routing
question uniqueness, facet registry references, and proposal coverage axes.

---

## Decisions

### Enforce bidirectional axis closure

The existing `recommended_facets ⊆ decision_axes` rule prevents extra recommendation axes. This
change adds `decision_axes ⊆ recommended_facets`, so every routing-relevant axis has explicit local
recommendations.

### Keep validation local to profiles

The rule belongs in capability-profile validation rather than proposal parsing because it describes
profile topology, not one proposal's metadata.

---

## Consequences

- Maintainers cannot add a decision axis without also documenting recommended facet values.
- Proposal facet validation remains separate and continues to resolve through the dynamic facet
  registry.

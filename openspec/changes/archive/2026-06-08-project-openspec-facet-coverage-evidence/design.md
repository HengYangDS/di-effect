# Design: OpenSpec Facet Coverage Evidence

---

## Context

The tracked dynamic facet registry owns coverage policy, and capability-local `capability.toml`
files own profile support metadata. The validator already checks required axes and authority-axis
coverage, but the evidence is computed inline and discarded.

---

## Decisions

### Add a derived matrix owner

Create `capability_profiles.coverage_matrix` to derive rows from profiles and the dynamic facet
coverage policy. Each row records declared axes, per-axis values, required-axis markers,
authority-group membership, and coverage gaps.

### Keep validation as a consumer

`validation.py` uses the matrix to produce the existing issue wording. The matrix does not load
policy files or profile files itself, so loading authority stays in the existing owner modules.

### Expose summary counts through the existing gate

The `capability-profiles` check reports row and gap counts alongside profile and live capability
counts. This gives maintainers inspection evidence without adding another command-plane surface.

---

## Consequences

- Future reporting can reuse the matrix instead of duplicating coverage logic.
- Coverage evidence stays derived and cannot become a second facet ownership registry.
- CLI output gains two summary rows while preserving exit-code behavior and issue wording.

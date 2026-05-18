# Design: align-execution-capsule-module-contract

---

## Context

The global execution capsule needs one bounded payload that includes coordination status,
governance readiness, capability readiness, and design-prep queue pressure. It already does that by
importing `transition_readiness_capsule_payload` from the transition readiness projection. The
strict module dependency proof then failed because `readiness/projection.py` was a concrete
same-assembly target without a typed module scope.

---

## Decision

Add `mod:di-effect-tooling.repo.transition_packs.projection` as a narrow module scope that owns:

- `di_effect_tooling.repo.transition_packs.catalog`
- `di_effect_tooling.repo.transition_packs.readiness.*`

The scope depends only on `mod:di-effect-tooling.repo.infrastructure` for command-plane text
formatting helpers. `mod:di-effect-tooling.repo.autonomy` gains one allowed dependency edge to this
projection scope.

---

## Rationale

The readiness projection and catalog are read-only projection surfaces. They are the correct
dependency boundary for the autonomy execution capsule because they expose current dual-rail facts
without executing profiles, proofs, providers, mutations, or branch operations.

The design deliberately does not register the full `transition_packs/` tree as one broad scope.
Planning, run, workcell, filesystem apply, and mutation preflight modules are different runtime
surfaces and should not become implicitly consumable by autonomy just because the capsule needs a
readiness snapshot.

---

## Validation

Focused validation covers:

- module dependency contract loading
- module dependency contract scan on the execution capsule
- full module dependency contract scan
- strict push proof retry after closeout

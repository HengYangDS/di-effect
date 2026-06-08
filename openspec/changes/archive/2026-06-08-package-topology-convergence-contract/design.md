# Design: Package Topology Convergence Contract

---

## Context

The repository has enough package topology prose to guide humans, but prose alone does not stop
agents from proposing visually clean package moves that preserve duplicated semantics. A minimal
contract record converts BP-039 migration gates into a reusable validation surface without moving
code prematurely.

---

## Decisions

- Place the record in `di_effect_tooling.repo.package.policy.topology.convergence`, the existing
  package topology policy owner.
- Keep the record additive and library-only.
- Require runtime slices to name `effect_boundary`, injected `Clock`, injected `EventBus`, evidence
  boundary, and Chronicle boundary.
- Reject forwarding shells, alias packages, compatibility wrappers, and technology-family staging
  packages as steady-state residue.
- Require a deletion target for every convergence record.

---

## Non-Claims

- This does not move current modules.
- This does not create a new package.
- This does not replace package metadata policy or import-boundary checks.

---

## Verification

- `python -m pytest --no-cov
  tests/unit/di_effect_tooling/repo/package/policy/topology/test_convergence.py`
- `python -m ruff check
  packages/di-effect-tooling/src/di_effect_tooling/repo/package/policy/topology/convergence.py
  tests/unit/di_effect_tooling/repo/package/policy`
- `di-effect repo check layout module-layout --changed-only --no-cache`

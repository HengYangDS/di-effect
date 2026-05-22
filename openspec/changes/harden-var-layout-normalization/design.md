# Design

## Decision

Keep `Check var layout` as the detector and `di-effect repo normalize layout-state-var --apply` as
the single repair entrypoint for local `var/` residue. The normalizer now mirrors the registered
root classes enforced by the detector instead of handling only a subset.

## Boundaries

- Do not register one-off local benchmark directories as canonical policy.
- Do not weaken the push hook or var-layout gate.
- Quarantine noncanonical runtime residue under `var/tmp/noncanonical/` so it is local, disposable,
  and outside tracked artifact authority.

## Validation

- Focused unit tests cover each normalized root class.
- Policy fast verifies changed-scope routing, var layout, and OpenSpec delta coverage.

# Design: python-312-epoch-switch

---

## Decision

The epoch switch removes the compatibility boundary rather than hiding it. Generic runtime helpers
that were only located in `di-effect-compat` because of py36 support move to a concrete foundation
package. Callers import the new canonical package directly; no `di_effect_compat` forwarding module
remains.

## Boundaries

The switch changes current support, not deferred target execution. Python 3.12 becomes the active
runtime floor. Design-prep deferred packs remain quarry evidence for P312/Rust/data-platform target
work, and provider execution remains gated by future owner tasks.

## Validation

The readiness payload is the proof oracle for the blocker closeout:

1. `package_below_target` must become `0`;
1. `activation_blockers` must become empty;
1. active Python 3.12 epoch policy files and the compat package must be absent;
1. strict push must pass without relying on Python 3.12 epoch gates.

# Design: python312-epoch-active-state

---

## Current Fact

`di-effect repo epoch python312-readiness --output json` already reports zero activation blockers,
all package floors at Python 3.12, all upper bounds including Python 3.14, retired compat package
and policy absent, and zero deferred design-prep packs. The old state name therefore describes an
action to run, not the current fact.

## State Model

- `activation-required`: at least one root/package/compat activation blocker remains.
- `ready-for-epoch-switch`: activation blockers are closed but deferred design-prep pack evidence
  still needs governed post-LTS routing.
- `active`: activation blockers are closed and deferred design-prep evidence is empty.

The `active` state remains conservative. It does not claim P312-only syntax, Rust runtime execution,
provider execution, or target backend support.

## Continuation

When the capsule sees terminal design-prep, no deferred packs, and Python 3.12 readiness `active`,
the next action becomes `open-post-lts-target-topology`. That directs the next batch toward explicit
target-topology/Rust-boundary work instead of repeating the completed epoch switch.

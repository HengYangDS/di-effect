# Change: python-312-epoch-switch

---

## Why

Python 3.12 epoch readiness now reports only two blockers: package runtime floors and the py36
compatibility boundary. Keeping those blockers after current-LTS design-prep is terminal wastes
agentic iteration and keeps strict push dependent on py36-era gates that no longer match the active
root interpreter.

## What Changes

- Raise the repository Python policy and package runtime floors to Python 3.12.
- Retire the `di-effect-compat` package and `.config/tooling/repo/py36_compat.toml` boundary.
- Move non-compat foundational runtime utilities into a concrete foundation package rather than
  keeping them behind a compatibility name.
- Remove or disable active Python 3.12 epoch gates from the current policy surface.
- Preserve design-prep as retained post-LTS quarry evidence; do not delete the locked worktree.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=python312-epoch-switch; reuse=extend; change=runtime readiness must
  report ready after package floors and Python 3.12 epoch boundary are retired;
  facet:lifecycle=runtime,validation
- `package-isolation`: subject=foundation-package-boundary; reuse=extend; change=foundational
  runtime helpers must live under a non-compat package once Python 3.12 is the active epoch;
  facet:lifecycle=authoring,validation
- `agent-surface-contracts`: subject=python312-agent-contract; reuse=extend; change=agent guidance
  must stop presenting Python 3.12 epoch as the active repository boundary after the epoch switch;
  facet:lifecycle=authoring,validation

## Impact

- Broad import migration from `di_effect_compat` to `di_effect_foundation`.
- Package metadata, generated inventory, policy gates, and docs may need synchronization.
- This is a destructive epoch switch; py36 support is intentionally not preserved.

## Non-Goals

- Implementing Rust hot-path runtime execution.
- Executing target data-platform backends.
- Deleting the locked design-prep worktree.
- Adding deprecated wrappers, aliases, or forwarding compatibility modules.

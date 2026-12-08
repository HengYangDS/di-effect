# Proposal

## Why

The supply refresh of 2026-12-08 resolved the lock with `uv lock --upgrade` and moved the pinned
tools, but left the type checker at `ty==0.0.114` in the root `check` dependency group. `uv lock
--upgrade` resolves within the declared specifiers, and an exact `==` admits one version, so it never
moves a dependency declared that way. The `package-isolation` capability already requires every
pinned tool to name the latest stable release outside the 24-hour cooldown; this pin breaks that
requirement.

ty's latest stable release outside the cooldown is 1.2.0, published on 2026-12-05; its newest release
was still inside the cooldown when this Change was written. The other exact pins in the `check`
group — deptry, import-linter, pip-audit and Ruff — already name their latest eligible releases.

## What Changes

- The root `check` group pins `ty==1.2.0`, and the lock is resolved again.
- The supply requirement gains a scenario stating that an exact version in a dependency manifest is
  a pin, checked against the latest eligible release like a tool pin, because resolving the lock
  does not move it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: the requirement "Declared Supply Tracks The Latest Stable Release Outside The
  Cooldown" gains the scenario for exact versions in a manifest.

## Impact

- `pyproject.toml` and `uv.lock`: ty moves from 0.0.114 to 1.2.0; no other package or version moves.
- The `types` Nox session runs the new release with the existing `.config/checks/ty/ty.toml`. Run
  with ty 1.2.0 over every package's source tree, it reports no diagnostic.
- ty moves from its 0.0 line to 1.x. Its command-line options and configuration keys used here are
  unchanged.
- No public API is changed or removed. Breaking changes: none.
- Out of scope: a check that refuses an outdated exact pin automatically; this Change states the
  rule, and the next supply refresh applies it.

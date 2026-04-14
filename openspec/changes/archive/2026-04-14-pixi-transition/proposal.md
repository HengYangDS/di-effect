# Proposal: Transition to Pixi as the authoritative environment substrate

---

## Why

The current host environment management relies on Conda/Micromamba, which is robust but has issues with speed, cross-platform deterministic locking, and deep integration with the monorepo's package structure.

Pixi provides:
- Faster dependency resolution.
- Better multi-environment support.
- Native lockfile support.
- Better integration with the project's task-driven architecture.

---

## What Changes

In scope:
- Define `pixi.toml` at the project root.
- Map all core and development dependencies to Pixi environments.
- Transition `justfile` to use `pixi run` for all core tasks.
- Update `di-effect env apply` and `doctor` to support Pixi.
- Publish v0.4.0 artifacts representing the new substrate.

Out of scope:
- Full removal of Conda support in this slice (keep it as a fallback).
- Migration of remote CI runners to Pixi (deferred to Stage 2).

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=repo substrate MUST transition to Pixi as the authoritative environment for local management; subject=host-env-substrate; reuse=extend; facet:lifecycle=runtime; facet:surface=cli; facet:consumer=agent,human; facet:authority=repo-local

---

## Impact

- Affected code/tests:
  - `pixi.toml` (new)
  - `justfile`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/env_management.py`
  - `AGENTS.md`

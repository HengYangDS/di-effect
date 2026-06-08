# Surface Ruff and ty Runtime Version Drift

## Summary

Teach the canonical Ruff and ty quality lanes to compare their runtime tool versions with the exact
pins declared by the repository dev requirements.

## Why

The repository pins Ruff and ty in dev requirements, but the command-plane wrappers previously only
verified that Ruff was importable or that a `ty` executable existed. A stale local tool environment
could therefore run a different analyzer version than the governed pin without any visible signal.

## What Changes

- Resolve expected Ruff and ty versions from `tool.di_effect.dev_requirements`.
- Compare the current Python interpreter's Ruff package metadata with the Ruff pin.
- Probe the resolved `ty` executable with `ty --version` and compare it with the ty pin.
- Emit non-blocking advisories on drift so local environments can still complete proof lanes while
  making stale tool versions visible.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-ty-version-drift-advisory; reuse=extend; change=canonical
  Ruff and ty quality lanes report runtime tool version drift against dev-requirement pins;
  facet:lifecycle=runtime,validation; facet:surface=python,policy

## Impact

- Local and CI Ruff/ty version drift becomes visible in canonical quality lanes.
- A future hard-fail version parity gate can build on this advisory once local environment refresh
  paths are clean.

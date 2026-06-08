# Surface mypy Runtime Version Drift

## Summary

Teach the canonical mypy quality lane to compare the selected interpreter's installed mypy version
with the exact mypy pin declared by the repository dev requirements.

## Why

The repository pins mypy in dev requirements, but the local wrapper previously only verified that
some mypy module was importable. A stale interpreter could therefore run a different mypy version
than the pinned CI environment without any visible signal.

## What Changes

- Resolve the expected mypy version from `tool.di_effect.dev_requirements`.
- Probe the selected interpreter for its installed mypy version.
- Emit an advisory when the selected interpreter version differs from the pinned dev requirement.
- Keep the advisory non-blocking so existing local environments can still complete proof lanes while
  making drift visible.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=mypy-version-drift-advisory; reuse=extend; change=canonical mypy
  quality lane reports selected-interpreter version drift against the dev-requirement pin;
  facet:lifecycle=runtime,validation; facet:surface=python,policy

## Impact

- Local and CI mypy version drift becomes visible in the canonical quality lane.
- A future hard-fail version parity gate can build on this advisory once the local environment
  refresh path is clean.

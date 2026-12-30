## Why

The owner asked on 2026-12-25 and again on 2026-12-30 that every governed repository's pinned
third-party supply move to its latest stable release (C-48). di-effect's `uv.lock` holds 82
packages that `uv lock --upgrade` moves to newer releases admitted by the repository's
`exclude-newer = "24 hours"` setting.

## What Changes

- `uv.lock`: refresh to the latest admitted releases (82 packages, including numpy 2.5.5 → 2.6.0,
  pyarrow 26.0.1 → 27.0.0, prefect 3.9.8 → 3.9.9, dagster 1.13.33 → 1.13.35, nox 2026.10.20 →
  2026.12.24, uvicorn 0.56.0 → 0.58.0, typer 0.29.3 → 0.30.3, croniter 7.0.0 → 8.0.1).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

`uv.lock` only. No runtime behaviour, API or toolchain pin changes.

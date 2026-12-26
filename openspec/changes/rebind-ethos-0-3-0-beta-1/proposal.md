# Proposal

## Why

ETHOS 0.3.0-beta.1 was published on 2026-12-26 at 00:12:51 UTC as a pre-release, tagged
`v0.3.0-beta.1` (annotated tag `c2788643`, peeling to `c007b0881`), with the release declaration
`ethos-0.3.0-beta.1.mise.toml`. The owner's rule R-68 asks every governed repository to move its
pin to each new ETHOS release at once. The same release carries the shared rule of Change
`measures-serve-their-outcome` (the design rule on derived measures and protected outcomes).
This repository pins ETHOS 0.2.0 and uv 0.13.15; C-48 moves uv to the latest stable release.

## What Changes

- Move `"github:HengYangDS/ethos"` in `.config/mise/config.toml` from 0.2.0 to 0.3.0-beta.1 and
  move `uv` from 0.13.15 to 0.14.0; regenerate `.config/mise/mise.lock` with native `mise lock`
  for the declared platforms.
- Apply the paradigm repair (`ethos lane repair-paradigm --apply`) so `openspec/config.yaml`'s
  design rules begin with the new shared design rule on derived measures and protected outcomes.
- Rebind the repository runtime to 0.3.0-beta.1 through `ethos hook install`.
- Record the move under `Unreleased` in `CHANGELOG.md`.

`uv.lock` names no outdated package (C-48 measured 0 items).

**BREAKING**: none. No command, output or package behaviour changes.

Out of scope: the Python lines and the CI image, which are already current; the publication to
the forge and the Lane's retirement, which follow landing.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs`). The Change moves pins and locked tools, it changes no behaviour of the
product.

## Impact

Only the toolchain pin, its lock and the changelog move.

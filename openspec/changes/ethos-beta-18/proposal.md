# Proposal: Bind ETHOS 0.2.0-beta.18

## Why

The repository runs ETHOS 0.2.0-beta.16. ETHOS 0.2.0-beta.18 is released and is the first
release that reads the `[screen]` declaration in `.ethos/profile.toml`. The archived
`screen-surface` Change removed the repository's raw screen writes and left that declaration to
the Change that bumps the pin to a release that reads it.

## What Changes

- `.config/mise/config.toml` pins `github:HengYangDS/ethos` to 0.2.0-beta.18, and
  `.config/mise/mise.lock` is regenerated from it.
- `.ethos/profile.toml` declares `[screen] modules`, the exact modules that write standard
  output and standard error.
- The interpreter test records beta.18 as the release under which the `behavior` gate's
  interpreter was read, after reading it.
- `.github/workflows/ci.yml` is regenerated from beta.18's projected template.

Out of scope: other tool pins, the lock of the Python packages, and the ETHOS `CLI Surface`
contract that the product added after beta.18.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The bind moves a pin and declares the presentation modules; no requirement changes.

## Impact

- `.config/mise/config.toml`, `.config/mise/mise.lock`, `.ethos/profile.toml`,
  `.github/workflows/ci.yml`, `tests/unit/repository/test_interpreter_matrix.py`, `CHANGELOG.md`.

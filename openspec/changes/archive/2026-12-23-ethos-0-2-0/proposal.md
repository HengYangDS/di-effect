# Proposal: Bind ETHOS 0.2.0

## Why

The repository runs ETHOS 0.2.0-beta.18. ETHOS 0.2.0 is released, and the owner approved moving
every governed repository to it.

## What Changes

- `.config/mise/config.toml` pins `github:HengYangDS/ethos` to 0.2.0, and
  `.config/mise/mise.lock` is regenerated from it.
- The lane's ETHOS runtime is rebound to the installed 0.2.0 runtime, and the projected CI
  workflow is checked against 0.2.0's template.
- The interpreter test records 0.2.0 as the release under which the `behavior` gate's
  interpreter was read, after reading it.
- `CHANGELOG.md` records the bind.

Out of scope: other tool pins, the lock of the Python packages, and any capability change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The bind moves a pin; no requirement changes.

## Impact

- `.config/mise/config.toml`, `.config/mise/mise.lock`,
  `tests/unit/repository/test_interpreter_matrix.py`, `CHANGELOG.md`. `.github/workflows/ci.yml`
  is checked and stays unchanged.

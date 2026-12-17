# Proposal: Bind ETHOS 0.2.0-beta.16

## Why

The repository runs ETHOS 0.2.0-beta.14. ETHOS 0.2.0-beta.16 is released, signed and read back,
and it upgrades from beta.14 directly. It ships the repairs of the five gaps this repository
reported on 2026-12-14, and it reads the four statuses of a decision record, so a replaced record
can stay a file instead of a line in the index.

## What Changes

- `.config/mise/config.toml` pins `github:HengYangDS/ethos` to 0.2.0-beta.16, and
  `.config/mise/mise.lock` is regenerated from it.
- The interpreter test records beta.16 as the release under which the `behavior` gate's
  interpreter was read, after reading it.
- DR-0052 returns as a file with the status `superseded` and DR-0054 as its successor, the form
  the index line kept in its place.

Out of scope: other tool pins, the lock of the Python packages, and any rule that beta.16 adds
beyond what its proof requires of this tree.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The bind moves a pin and restores a record; no requirement changes.

## Impact

- `.config/mise/config.toml`, `.config/mise/mise.lock`,
  `tests/unit/repository/test_interpreter_matrix.py`, `docs/decisions/`, `CHANGELOG.md`.

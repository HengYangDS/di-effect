# Proposal

## Why

The proof's static gate runs Ruff isolated from the repository's configuration, at a line width of
100, and the repository's configuration cannot narrow what it enforces. The repository's own Ruff
configuration ignores `E501`, so a line of 101 characters inside a string passes the local lint
session and is refused by the gate. Two owners of one rule give two verdicts; a declaration that the
gate overrides only misleads the person who reads it.

## What Changes

- `.config/checks/ruff/ruff.toml` stops ignoring `E501`. Its line length is already 100, the width
  the gate and the formatter use. On the current tree the change adds no finding.
- A new capability states that the repository's own check configuration enforces at least what the
  proof's gates enforce, so a local run reaches the gate's verdict.

## Capabilities

### New Capabilities

- `repository-checks`: what the repository's own check sessions enforce, relative to the proof's
  gates.

### Modified Capabilities

None.

## Impact

- `.config/checks/ruff/ruff.toml`: one entry removed from `lint.ignore`.
- The `lint` Nox session now reports an overlong line, as the static gate already does. No source
  file changes; no dependency, API or behaviour of a package changes.
- Out of scope: the gate's own rule selection, which ETHOS owns.

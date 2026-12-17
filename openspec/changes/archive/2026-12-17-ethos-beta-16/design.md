# Design: Bind ETHOS 0.2.0-beta.16

## Context

ETHOS releases reach this repository through one pin in `.config/mise/config.toml` and its
lock. The tests read the pin: `test_interpreter_matrix.py` records the release under which the
`behavior` gate's interpreter was last read and fails when the pin moves without that reading.
DR-0052 was withdrawn to one index line on 2026-12-16 because beta.14 accepted only `accepted`.

## Goals / Non-Goals

- Goal: the repository runs and is proved under ETHOS 0.2.0-beta.16.
- Goal: DR-0052 is kept as the superseded record it is.
- Non-goal: adopting a rule beta.16 adds that this tree's proof does not require.
- Non-goal: moving any other tool pin or the package lock.

## Decisions

### D1. Bind the release directly from beta.14

beta.16's release notes name beta.14 among the releases it upgrades from, so no intermediate bind
to beta.15 is needed. No ETHOS release waits for the third-party release age.

### D2. Read the `behavior` interpreter before recording the release

The test asks that the interpreter be read under the bound release first. The full proof's
`behavior` gate runs it; its result names the interpreter, and only then does the test record
beta.16.

### D3. Restore DR-0052 as a superseded file

beta.16 reads `superseded` with `superseded_by`. DR-0052 returns from `9a63f4e0b` with its
status set to `superseded` and `superseded_by: DR-0054`, and the index row links the file again.

## Risks / Trade-offs

- beta.16 adds checks a tree that passed beta.14 may not meet. The full proof finds them; each is
  repaired in this Change only when it is a defect of this tree, and named otherwise.
- The interpreter reading rests on one proof run. A later release reads it again, as the test asks.

## Verification

The repository's tests and checks pass on the lane, and the full proof of the archive head passes
under beta.16.

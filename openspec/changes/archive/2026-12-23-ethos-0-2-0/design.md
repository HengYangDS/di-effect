# Design: Bind ETHOS 0.2.0

## Context

ETHOS releases reach this repository through one pin in `.config/mise/config.toml` and its
lock. The pin is 0.2.0-beta.18; 0.2.0 is released and installed on this host. The interpreter
test records the release under which the `behavior` gate's interpreter was read and fails when
the pin moves without that reading.

## Goals / Non-Goals

### Goals

- The repository runs and is proved under ETHOS 0.2.0.
- The lane runtime, the projected CI workflow and the interpreter record follow the pin.

### Non-Goals

- Moving any other tool pin or the package lock.
- A capability change; no requirement moves.

## Decisions

### D1. Bind the release from beta.18

The pin names one exact release and `mise.lock` holds its platform archives; mise installs
0.2.0 from the lock. No other tool pin moves. The CI workflow is regenerated from 0.2.0's
projected template when `ethos lane project --check` reports drift; otherwise it stays.

### D2. Rebind the lane runtime and read the behavior interpreter

The lane's ETHOS hook is rebound to the installed 0.2.0 runtime with `ethos hook install
--runtime`. The test asks that the interpreter be read under the bound release first; the full
proof's `behavior` gate runs it, its result names the interpreter, and the test records 0.2.0.

## Risks / Trade-offs

- 0.2.0 adds checks a tree that passed beta.18 may not meet. The full proof finds them; each is
  repaired in this Change only when it is a defect of this tree, and named otherwise.
- The interpreter reading rests on one proof run; a later release reads it again.

## Verification

The repository's tests and checks pass on the lane, `ethos lane project --check` conforms, and
the full proof of the archive head passes under 0.2.0.

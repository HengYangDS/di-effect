# Proposal: retired-python-module-command-assertions

## Summary

Remove per-command retired Python module invocation assertions from the CLI inventory test and
centralize the corresponding source-level backstop in residue-boundary.

## Problem

The CLI inventory test already rejected every direct `di_effect` module-command entry, but it also
carried a long list of retired module-command strings as individual negative assertions. Those exact
strings kept historical command surfaces alive inside a broad inventory test instead of treating
them as residue.

## Scope

- Delete the redundant per-command retired Python module negative assertions from the inventory
  test.
- Keep the broad inventory assertion that command output cannot expose direct `di_effect`
  module-command entries.
- Extend residue-boundary coverage for the retired module-command invocation strings.
- Update proof-baseline authority for the new residue marker.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=retired-python-module-command-residue; reuse=extend; change=active
  residue-boundary rejects retired Python module command invocation strings.

## Non-Goals

- Removing current internal module names that still back command-plane registry entries.
- Changing command-plane inventory generation behavior.
- Rewriting archived historical records.

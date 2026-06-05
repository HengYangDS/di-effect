# Proposal: env-bootstrap-command-residue

## Summary

Move retired env/bootstrap command-form detection out of ad hoc env surface string lists and into
the shared residue-boundary policy.

## Problem

The env command surface tests scanned the correct active files, but they carried the old internal
env/bootstrap invocation strings as local forbidden-command constants. That kept retired command
forms alive inside a broad surface test instead of expressing them as centralized residue policy.

## Scope

- Add a residue-boundary marker for retired env/bootstrap module invocation forms.
- Register the shared retired-command marker helper in the canonical policy surface inventory.
- Replace the env surface test's local forbidden-command constants with shared residue-boundary
  scanning.
- Keep the positive env command-plane assertions for public env commands.
- Update proof-baseline authority for the new residue marker.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=env-bootstrap-command-residue; reuse=extend; change=active
  residue-boundary rejects retired env/bootstrap module invocation forms and keeps shared helper
  surfaces inventoried.

## Non-Goals

- Changing public `di-effect env ...` commands.
- Removing the active env command surface tests.
- Rewriting archived historical records.

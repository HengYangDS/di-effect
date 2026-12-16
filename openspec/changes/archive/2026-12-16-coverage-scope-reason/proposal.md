# Proposal: State Why the Noxfile Owes No Coverage

## Why

The coverage floor of 95 binds the nine package `src` trees, and ETHOS's behaviour gate asks for
coverage only of files without a role. `.gitattributes` gives the examples and the build hook a role
with a line that says why. `noxfile.py` has its role, `tooling`, with no reason beside it, so a
reader cannot tell whether leaving it outside the floor was meant.

## What Changes

- `.gitattributes` gains one comment above `noxfile.py ethos-role=tooling` that says what runs the
  file and which tests hold it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- One comment in `.gitattributes`. No role, coverage setting, code or accepted requirement changes.

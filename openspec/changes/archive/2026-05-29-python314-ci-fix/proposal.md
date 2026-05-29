# Proposal: Python 3.14 CI Fix

## Why

The Python 3.14 dependency convergence change reached hosted GitLab but exposed two current-active
runtime mismatches in the Python 3.13 portability lane:

- the stdlib optional dependency registry still described `pydantic>=2.13.3` while the package
  metadata and generated requirements now require `pydantic>=2.13.4`;
- Typer 0.26 generates command group objects that are no longer `isinstance(click.Group)` even
  though they still expose the command-map shape used by doctor command selection.

Both failures are direct closure defects for the already-published dependency convergence commit.

## What Changes

- Align the stdlib pydantic descriptor with the package optional dependency floor.
- Make doctor command selection treat command-map objects structurally instead of requiring a Click
  concrete class.
- Add focused tests that cover structural command groups without depending on the local Typer
  version.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=dependency-floors; reuse=extend; change=optional dependency descriptors
  must stay synchronized with package optional dependency floors; facet:surface=schema;
  facet:lifecycle=validation
- `proof-lane-execution`: subject=hosted-python-portability; reuse=extend; change=doctor command
  selection must remain stable across the active Python support window when Typer emits structural
  command groups; facet:surface=cli; facet:lifecycle=validation

## Non-Goals

- No Cyclopts migration in this hotfix.
- No change to pydantic optionality.
- No new dependency authority.

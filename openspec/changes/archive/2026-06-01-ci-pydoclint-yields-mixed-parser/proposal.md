# Proposal: CI Pydoclint Yields Mixed Parser

---

## Why

The follow-up hosted portability lanes for `eb933362a` proved that the first pydoclint parser
compatibility fix crossed the dev-toolchain import boundary, but the new focused test failed under a
second mixed parser shape. In that shape `DocstringYields` already exists, but it is not a
`DocstringReturns` subclass, while `Docstring.many_yields` still needs repo-owned normalization.

## What Changes

In scope:

- Normalize `many_yields` directly from parser metadata entries whose `is_generator` flag is true.
- Add a focused test for an existing non-subclass `DocstringYields` type.
- Extend the runtime-readiness contract to cover existing fork yield metadata classes.

Out of scope:

- Dependency lock changes.
- CI template changes.
- Any broader pydoclint policy change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=pydoclint-dev-toolchain-compatibility; reuse=extend; change=the
  pydoclint parser compatibility adapter must preserve generator metadata when an existing
  `DocstringYields` class is not a `DocstringReturns` subclass; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Runtime implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/python/pydoclint/runner.py`

- Tests:

  - `tests/unit/di_effect_tooling/python/pydoclint/test_runner.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`

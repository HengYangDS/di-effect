# Enable Ruff Docstring and Refurb Families

## Summary

Enable Ruff's `DOC` and `FURB` rule families in the canonical Python lint lane.

## Why

The repository already used selected pydoclint preview rules and separate pydoclint gates, but the
Ruff configuration did not select the full stable `DOC` family. Refurb also surfaced Python 3.12+
modernization opportunities that Ruff can enforce continuously after the existing findings are
resolved.

## What Changes

- Add `DOC` and `FURB` to `tool.ruff.lint.select`.
- Keep existing explicit preview `DOC*` selections because `explicit-preview-rules` requires exact
  preview rule codes.
- Resolve existing Refurb findings with Ruff auto-fixes plus direct single-item membership
  simplifications.
- Expand the quality-entrypoint regression test to require the broader Ruff family set.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-doc-refurb-families; reuse=extend; change=canonical Ruff lint
  policy enables docstring-contract and Refurb modernization families; facet:lifecycle=runtime,
  validation; facet:surface=python,policy

## Impact

- CI and local Ruff lanes now enforce additional docstring-contract checks and Python modernization
  checks.
- Existing Refurb drift is fixed in code rather than hidden behind ignores.

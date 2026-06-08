# Enable Ruff Modern and Specialized Families

## Summary

Enable additional Ruff rule families that were clean or had only small mechanical drift in the
governed Python scope.

## Why

The canonical Ruff configuration did not yet use several Python 3.12, async, logging, path,
framework, import-convention, pandas, TODO, and fixme rule families. Most of these families were
already clean. The remaining findings were small enough to fix directly, so the repository can make
that cleanliness part of CI instead of relying on local convention.

## What Changes

- Add `ANN`, `ASYNC`, `EXE`, `FA`, `LOG`, `PTH`, and `SLOT` to `tool.ruff.lint.select`.
- Add `AIR`, `CPY`, `DJ`, `FAST`, `ICN`, `INT`, `NPY`, `PD`, `FIX`, `TD`, and `YTT` to
  `tool.ruff.lint.select`.
- Resolve existing findings for async timeout parameter naming, XML import conventions, direct test
  logger construction, and fallback string subclass slots.
- Expand the quality-entrypoint regression test to require the broader Ruff family set.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-modern-specialized-families; reuse=extend; change=canonical
  Ruff lint policy enables modern Python and specialized Ruff families; facet:lifecycle=runtime,
  validation; facet:surface=python,policy

## Impact

- CI and local Ruff lanes now enforce more Ruff-native Python hygiene checks.
- Existing small drift is fixed in code rather than hidden behind ignores.

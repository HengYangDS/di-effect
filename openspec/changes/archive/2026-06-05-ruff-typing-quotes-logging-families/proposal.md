# Enable Ruff Typing, Quote, and Logging-Format Families

## Summary

Enable Ruff `PYI`, `Q`, and `G` families in the canonical lint configuration and align quote linting
with the repository's single-quote formatter style.

## Why

The governed Python scope had no remaining `Q` or `G` findings once quote linting used the same
inline quote style as Ruff format. `PYI` exposed a small set of typing hygiene issues that could be
fixed directly, including context-manager return types, unused private type variables, private
protocol naming, and `collections.abc.Set` aliases.

## What Changes

- Add `PYI`, `Q`, and `G` to `tool.ruff.lint.select`.
- Add `tool.ruff.lint.flake8-quotes.inline-quotes = "single"`.
- Fix existing `PYI` findings instead of hiding them with per-file ignores.
- Extend the quality-entrypoint regression tests to require the new families and quote alignment.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-typing-quotes-logging-families; reuse=extend;
  change=canonical Ruff lint policy enables typing-stub, quote, and logging-format families;
  facet:lifecycle=runtime,validation; facet:surface=python,policy

## Impact

- CI now catches drift in Ruff quote style, logging-format calls, and PYI typing hygiene.
- Ruff quote linting no longer conflicts with the canonical formatter quote style.

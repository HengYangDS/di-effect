# Enable Ruff Suppression Hygiene Rules

## Summary

Enable Ruff's suppression hygiene rules in the canonical Ruff lint configuration.

## Why

The repository already uses many targeted `noqa` and Ruff range suppressions for active Ruff
diagnostics. Without `RUF100` through `RUF104` in the normal Ruff rule set, stale, redirected,
invalid, or unmatched suppressions can remain after code or policy changes and make future lint debt
harder to audit.

## What Changes

- Add `RUF100`, `RUF101`, `RUF102`, `RUF103`, and `RUF104` to `tool.ruff.lint.extend-select` so the
  normal Ruff check lane validates stale, redirected, invalid, or unmatched suppressions.
- Add a quality-entrypoint regression test that requires the suppression hygiene rules to stay
  explicitly selected.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-ruf100-unused-noqa; reuse=extend; change=canonical Ruff lint
  policy explicitly enables Ruff suppression hygiene validation; facet:lifecycle=runtime,validation;
  facet:surface=python,policy

## Impact

- Future stale, redirected, invalid, or unmatched Ruff suppressions fail the standard Ruff check
  lane.
- Existing `noqa` directives remain intact when they still suppress active Ruff diagnostics under
  the full canonical rule set.

# Proposal: Strict Quality Budget Baseline Sync

## Why

Strict branch publication required the Ruff ignored-selector advisory budget to be synchronized to
the current full-repository baseline. The policy TOML was updated, but the loader contract test
still asserted the previous baseline values, causing changed tests to fail before the full strict
quality audit could run.

## What Changes

- Update the lint-gate policy loader test to assert the current ignored-selector advisory budget
  total, sampled rule budget, and sampled path-root budgets.
- Preserve the distinction between ordinary Ruff advisory budgets and ignored-selector advisory
  budgets.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=strict-quality-ignored-advisory-baseline; reuse=extend; change=policy
  loader tests must track the same ignored-selector Ruff advisory baseline values as the strict
  quality TOML so protected branch publication validates the budget contract consistently;
  facet:surface=cli; facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No change to Ruff selectors or strict audit execution semantics.
- No broad Ruff debt cleanup in this closeout batch.
- No skipped strict-audit lane.

## Impact

- Changed tests and full strict quality audit now agree on the current ignored-selector advisory
  baseline.

# Proposal: Dependency Test SSOT Fix

## Why

Hosted Python portability proved that one dependency test still hard-coded the previous DuckDB floor
after dependency metadata and generated requirements moved forward. That repeats the same drift
class as the pydantic descriptor issue: tests should compare generated dependency outputs to the
current owner metadata instead of freezing a point-in-time floor.

## What Changes

- Derive the DuckDB expectation in `test_dev_requirements` from package metadata.
- Keep the regression that rejects the retired `duckdb>=0.9.0,<1.` floor.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=dependency-floors; reuse=extend; change=dependency floor tests must
  derive current floors from owner metadata instead of hard-coding upgraded values;
  facet:surface=schema; facet:lifecycle=validation

## Non-Goals

- No further dependency upgrades.
- No dependency authority changes.

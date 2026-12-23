# Proposal: A Daily Job That Publishes Compared Values With Their Verdicts

## Why

The compare, the checked write and the verdict log exist, and no job uses them together. Claims have
no table in the lake, so a compare cannot name the tables that it rests on. A value and the verdict
that admits it would be two commits, so a reader can meet one without the other.

## What Changes

- **Claims table.** `io/storage/lakehouse/claims.py` adds `ensure_claims_table`, `append_claims` and
  `read_claims`: one append-only table for each dataset, in the form `build_claim` and
  `build_correction` return. A claim that is stored already is not stored again.
- **Values with verdicts.** `publish_verdicts` takes `write`, which runs in the publication's
  transaction and not at all when the verdicts were already published.
- **Daily job.** `examples/data_platform/compare/pipeline.py` lands two vendors' daily bars as
  claims, compares every day they hold, and publishes the values with their verdicts. A blocked day
  fails the step after the other days are published; an unchanged day publishes nothing. The
  examples' Dagster code location loads it.
- **Documentation.** The research-zone guide and the example's README.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-lake`: adds the requirements `A Claim Is Stored Once` and `A Published Value Commits
With Its Verdict`.

## Impact

- New `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/claims.py` and `_records.py`,
  which takes the row reading and writing out of `verdicts.py`.
- New example package `examples/data_platform/compare/`; the example catalog, its index, two READMEs
  and the Dagster code location.
- Tests for each, and `noxfile.py`.

Out of scope: real vendors; coverage registration, pending corrections and falsifications in the
job; storing blocked compares; a way to pass a named release to the scheduled job.

# Proposal: A Daily Job That Publishes Compared Values With Their Verdicts

## Why

The compare, the checked write and the verdict log exist, and no job uses them together. Claims have
no table in the lake, so a compare cannot name the tables that it rests on. A value and the verdict
that admits it would be two commits, so a reader can meet one without the other.

## What Changes

- **Claims table.** `io/storage/lakehouse/claims.py` adds `ensure_claims_table`, `append_claims`,
  `claim_keys` and `read_claims`: one append-only table for each dataset in `raw`, in the form
  `build_claim` and `build_correction` return. A claim that is stored already is not stored again.
- **Correction digest.** `build_correction` refuses an `after_digest` that is not its payload's.
- **Write discipline.** `ensure_claims_table` and `ensure_verdict_log` set it.
- **Values with verdicts.** `publish_verdicts` takes `write`, which runs in the publication's
  transaction and not at all when the verdicts were already published.
- **Daily job.** `examples/data_platform/compare/pipeline.py` lands two vendors' daily bars as
  claims, compares every day they hold, and publishes the values with their verdicts. A day that is
  blocked, withdraws a published key or raises an error does not hold back the others and fails the
  step after them; an unchanged day publishes nothing. The
  examples' Dagster code location loads it.
- **Documentation.** The research-zone guide and the example's README.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-lake`: adds the requirements `A Claim Is Stored Once`, `A Published Value Commits With
Its Verdict` and `The Daily Compare Publishes Each Admitted Day`; names the claims and the compared
  values in `Lake tables live in policy namespaces`, `Each table has one writer` and `The lake write
discipline is set before every write`.
- `data-platform`: `Claims And Corrections` refuses a wrong after digest.

## Impact

- New `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/claims.py` and `_records.py`,
  which takes the row reading and writing out of `verdicts.py`.
- New example package `examples/data_platform/compare/`; the example catalog, its index, two READMEs
  and the Dagster code location.
- Tests for each, and `noxfile.py`.

Out of scope: real vendors; coverage registration, pending corrections and falsifications in the
job; storing blocked compares; a way to pass a named release to the scheduled job.

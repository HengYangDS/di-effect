# Proposal: Domain Reference Objects, the Dataset Contract, and the Two-Source Compare

## Why

DR-0059's Change sequence makes "Domain and contract" the step after the time contract and zipper:
one merged `DatasetContract`, the reference objects (instrument, alias, issuer, calendar, source and
licence), claims with corrections, verdicts and evidence, and one daily dataset compared across two
sources with a blocking gate, a correction and a rerun. The repository has the time contract and the
claims zipper for CDC events (`di_effect_data.cdc.state.claims`), and the governance guide states
the domain model only as target practice. Nothing models the domain objects, validates a dataset
contract, applies a correction to a source's view, records a verdict or compares two sources at a
knowledge cutoff.

## What Changes

- Add `di_effect_data.domain`: `Instrument`, `InstrumentAlias` with a supplier validity interval and
  a knowledge time, `Issuer`, `TradingCalendar` with `Session`, `DataSource` and `Licence` with the
  classification lattice and the per-key licence algebra. `resolve_alias` resolves a source code at
  a valid time and a knowledge time; `combine_licences` unions prohibitions, intersects allowed
  purposes and regions, takes the minimum retention and the least upper bound classification, and
  refuses an empty intersection or a co-location conflict.
- Add `di_effect_data.contract.dataset`: the merged `DatasetContract` schema (identity and version,
  fact shape and logical key, sources, read modes, arbitration, comparison, coverage, completeness,
  revision, window, gate, quality checks, retention and evidence), `contract_mode` deriving the mode
  from `fact_kind` and `temporal_shape`, and `validate_dataset_contract` refusing a missing section,
  an unknown value, a non-fail-closed gate and an event contract without a row-level `as_of` read.
- Add `di_effect_data.contract.claims`: the homogeneous claims table (`build_claim`,
  `build_correction`), the corrected source view (`corrected_source_view`) applying append,
  overwrite, delete and ignore corrections at a knowledge cutoff, reporting two effective
  corrections on one target as an unresolved conflict and a version-bound expiry as an evidence
  row, and the verdict and evidence rows (`verdict_row`, `evidence_row`).
- Add `di_effect_data.contract.compare`: `compare_sources` comparing two sources' corrected views
  at one knowledge cutoff by the contract's field comparators, writing difference rows with digests
  and magnitudes only, and returning a gate verdict (`pass`, `block` or `unknown`; unknown blocks).
- Add the daily two-source example: two vendor sources for daily bars, a compare that blocks on a
  conflict, a correction with a distinct approver, a rerun that passes, and an earlier cutoff that
  reads the old difference and the old gate verdict.
- Add the `data-platform` spec delta: `Dataset Contract`, `Domain Reference Objects`, `Claims And
Corrections`, `Verdicts And Evidence`, and `Two-Source Compare And Gate`.
- Add the guide `docs/guides/data-platform/domain-and-contract.md` and its index row.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: `Dataset Contract`, `Domain Reference Objects`, `Claims And Corrections`,
  `Verdicts And Evidence` and `Two-Source Compare And Gate` are added.

## Impact

- `packages/di-effect-data/src/di_effect_data/domain/` (new) and
  `packages/di-effect-data/src/di_effect_data/contract/` (new).
- `tests/unit/di_effect_data/domain/`, `tests/unit/di_effect_data/contract/` (new).
- `examples/data_platform/quant/_daily_two_source/`, `examples/data_platform/quant/daily_two_source.py`
  and `examples/example_catalog.py`.
- `docs/guides/data-platform/domain-and-contract.md`, `docs/guides/data-platform/README.md`,
  `openspec/specs/data-platform/spec.md`.
- Out of scope: storage or catalog access, the pin registry, orchestration IR and resource
  projection, identity and OpenMetadata, the cross-table falsification and the flip guard, the
  quality-check, `legal_hold` and `retention_days` readers, and the archive and factors steps. They
  belong to later steps of DR-0059's Change sequence.

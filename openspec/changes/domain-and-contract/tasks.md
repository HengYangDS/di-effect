# Tasks

## 1. Domain reference objects

- [x] 1.1 Model the instrument, alias and issuer. Done when `domain/instrument.py` holds
      `Instrument`, `InstrumentAlias`, `Issuer` and `resolve_alias`, the records refuse empty
      identity text and an unknown instrument class, and `resolve_alias` answers at a valid time
      and a knowledge time so a later-known retroactive alias changes only the later read.
- [x] 1.2 Model the trading calendar and sessions. Done when `domain/calendar.py` holds
      `Session` and `TradingCalendar`, refuses an unknown timezone, a malformed date or time and a
      session that closes before it opens, and answers `is_trading_day` and `sessions_for`.
- [x] 1.3 Model the data source and licence. Done when `domain/source.py` holds `Licence`,
      `DataSource`, `join_classification` and `combine_licences`, the combination follows the
      per-key algebra, and an empty purpose or region intersection or a co-location conflict is
      refused.

## 2. The merged DatasetContract

- [x] 2.1 Validate the contract. Done when `contract/dataset.py` holds `contract_mode` and
      `validate_dataset_contract`, the required sections are checked, a missing section or an
      unknown value is reported, a gate that is not fail-closed is reported, and an event contract
      without a row-level `as_of` read is refused.
- [x] 2.2 Derive the fact mode. Done when event is `append`, state with point is `revision` or
      `document` for `object_ref`, attribute with interval is `interval`, and an unsupported pair
      is refused.

## 3. Claims, corrections, verdicts and evidence

- [x] 3.1 Build the claims and corrections. Done when `contract/claims.py` holds `build_claim`,
      `build_correction`, `verdict_row` and `evidence_row`, a correction targets one claim or a
      key, refuses a submitter-set `known_from` and a self-approval, and assigns its knowledge
      time at publication.
- [x] 3.2 Derive the corrected source view. Done when `corrected_source_view` applies append,
      overwrite, delete and ignore at a knowledge cutoff, keeps the source identity with the
      correction as provenance, reports two effective corrections resolving to one row as a conflict,
      reports a version-bound expiry as an evidence row and leaves an earlier cutoff unchanged.

## 4. Two-source compare and gate

- [x] 4.1 Compare two sources at one knowledge cutoff. Done when `contract/compare.py` holds
      `compare_sources`, field comparators (exact, decimal threshold and precision, null
      semantics) produce difference rows with digests and magnitudes only, and the gate is pass,
      block or unknown with unknown blocking.
- [x] 4.2 Cover the daily two-source scenario. Done when the example
      `examples/data_platform/quant/daily_two_source.py` runs two vendor sources, blocks on a
      conflict, applies a correction and a rerun that passes, and reads the old difference and
      gate at the earlier cutoff, and the example catalog lists it.

## 5. Tests

- [x] 5.1 Cover the domain objects and the contract. Done when the tests falsify the alias two
      axes, the licence algebra and its refusals, the contract validation refusals and the mode
      derivation.
- [x] 5.2 Cover the claims, corrections, verdicts and evidence. Done when the tests falsify each
      correction content type, the conflict, the expiry evidence row, the verdict supersedes
      chain and the earlier cutoff.
- [x] 5.3 Cover the compare, gate and rerun. Done when the tests falsify the two-source compare
      at one cutoff, the block, the pending-correction unknown, the correction rerun passing and
      the earlier cutoff reading the old difference and gate.

## 6. Specification and guide

- [x] 6.1 Add the four requirements in the `data-platform` delta. Done when every scenario names
      the tests that falsify it and `openspec validate --all --strict --json` passes.
- [x] 6.2 Write the guide. Done when `docs/guides/data-platform/domain-and-contract.md` describes
      the domain objects, the contract, the claims and corrections, the verdict and evidence rows
      and the compare and gate, and the guide index lists it.

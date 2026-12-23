# Tasks

## 1. Lake tables

- [x] 1.1 Move the record reading and writing of `verdicts.py` into `_records.py`. Done when the
      verdict tests pass unchanged.
- [x] 1.2 Add `ensure_claims_table`, `append_claims` and `read_claims`. Done when claims and
      corrections read back equal, a second landing adds nothing, other content under a stored id is
      refused, and two processes landing the same claims store them once.
- [x] 1.3 Add `write` to `publish_verdicts`. Done when a failing `write` leaves no verdict and a
      repeated publication does not run it.

## 2. Daily job

- [x] 2.1 Add `examples/data_platform/compare/` with its spec, projection and README, and register it
      in the example catalog, the index, the READMEs and the Dagster code location. Done when the
      example checks and the code-location tests pass.
- [x] 2.2 Prove the job on a real catalog and list the module in `noxfile.py`. Done when the sample
      day blocks, a correction lets it publish values with their verdicts, an unchanged run adds no
      snapshot, and a later delivery appends a revision.

## 3. Specification and documentation

- [x] 3.1 Write the `research-lake` delta. Done when `openspec validate daily-compare-job --strict`
      and `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 3.2 Describe the claims table and `write` in the research-zone guide. Done when its example
      reads claims with `read_claims`.

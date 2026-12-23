# Tasks

## 1. Compare

- [x] 1.1 End the evidence reference with the input digest. Done when two partitions at one cutoff
      have different references and a rerun has the same one.
- [x] 1.2 Give a rerun the published verdict's own `supersedes`. Done when a rerun with its own
      verdicts as the previous ones returns equal rows.

## 2. Verdict log

- [x] 2.1 Add `ensure_verdict_log`, `publish_verdicts` and `last_verdicts`. Done when a published
      compare is read back in the form the next compare takes, and publishing it again writes no
      row.
- [x] 2.2 Refuse a blocked compare, a replay, a verdict not later than the last one, a stored id
      with other content and a verdict judged without the log. Done when each leaves both tables
      unchanged.
- [x] 2.3 Prove the whole path on a real catalog, with a second process publishing the same key and
      another dataset in between; list the module in `noxfile.py`. Done when these tests pass on
      SQLite and Postgres catalogs.

## 3. Specification and documentation

- [x] 3.1 Write the two spec deltas. Done when `openspec validate verdict-log --strict` and
      `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 3.2 Show the path in the two guides. Done when they name the three functions and both tables.

# Tasks

## 1. Factor input pins

- [x] 1.1 Replace the factor dataset's `source_revision` and `source_fingerprint` columns with
      `source_catalog`, `source_snapshot` and `source_digest`; record the catalog alias and the
      snapshot the transaction read; keep the recompute key on the digest and factor version.
      Done when the factor job integration tests pass.
- [x] 1.2 Update the research example README and the DuckLake research zone guide. Done when the
      docs gates pass.

## 2. Specs and verification

- [x] 2.1 Write the `research-factors` delta with acceptance tests. Done when
      `openspec validate research-factor-input-pins --strict` and
      `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 2.2 Run the research unit and integration tests, Ruff, and the docs gates. Done when all
      pass.

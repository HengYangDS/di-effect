# Tasks

## 1. The tests that falsify each clause

- [x] 1.1 Add `test_a_refused_entry_sends_nothing` to
      `tests/unit/di_effect_governance/test_openmetadata.py`: an entry with no owner and an unknown
      tier, registered against a recording client. Done when it raises `ValueError` naming the tier
      and the client records no request.
- [x] 1.2 Add `test_the_package_declares_no_openmetadata_ingestion` to
      `tests/unit/di_effect_governance/test_package_extras.py`: the manifest's dependencies and
      extras, and every parsed import under the package's `src`. Done when
      `openmetadata-ingestion` and `openmetadata_ingestion` are both absent and the test fails when
      either is introduced.
- [x] 1.3 Add `tests/integration/di_effect_governance/test_run_identifier.py`: a run whose spans
      carry `di.run_id` and whose event is built with that identifier. Done when the event's
      `run.runId` equals the span's `di.run_id`.

## 2. The binding

- [x] 2.1 Add an acceptance line to every scenario of `catalog-lineage`, and two scenarios where a
      requirement states a clause no scenario carried (no ingestion dependency; the run identifier
      its spans carry). Done when `openspec validate catalog-lineage-acceptance --strict` passes.
- [x] 2.2 Add `catalog-lineage` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.
      Done when the two binding tests pass for it.

## 3. Verification

- [x] 3.1 Run the new and neighbouring tests: `tests/unit/di_effect_governance/` and
      `tests/integration/di_effect_governance/`. Done when all pass.
- [ ] 3.2 Break each new test's subject and confirm its test fails, then restore: a register path
      that PUTs before refusing; `openmetadata-ingestion` added to an extra; an event built with a
      different run identifier. Done when each mutation fails its named test.
- [ ] 3.3 Run the repository's own checks on the Change's files: `mise run fix`, Ruff, Prettier,
      markdownlint. Done when each reports no change.

## 4. The review's findings

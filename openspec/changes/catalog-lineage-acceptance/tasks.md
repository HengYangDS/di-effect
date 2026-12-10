# Tasks

## 1. The tests that falsify each clause

- [x] 1.1 Add `test_a_refused_entry_sends_nothing` to
      `tests/unit/di_effect_governance/test_openmetadata.py`, parametrized over an entry without
      columns and one with an unknown tier, both without an owner, registered against a recording
      client. Done when each raises `ValueError` naming its cause and the client records no request.
- [x] 1.2 Add `test_the_package_declares_no_openmetadata_ingestion` to
      `tests/unit/di_effect_governance/test_package_extras.py`: the manifest's dependencies and
      extras, and every parsed import under the package's `src`. Done when
      `openmetadata-ingestion` and `openmetadata_ingestion` are both absent and the test fails when
      either is introduced.
- [x] 1.3 Add `tests/integration/di_effect_governance/test_run_identifier.py`: a run whose spans
      carry `di.run_id` and whose event is built with that identifier. Done when the event's
      `run.runId` equals the span's `di.run_id`.
- [x] 1.4 Make `test_a_tier_maps_to_its_tier_tag` build the scenario's own entry, `silver` with the
      domain `Finance`, and move the no-domain case to its own test. Done when both pass.

## 2. The binding

- [x] 2.1 Add an acceptance line to every scenario of `catalog-lineage`, and two scenarios where a
      requirement states a clause no scenario carried (no ingestion dependency; the run identifier
      its spans carry). Done when `openspec validate catalog-lineage-acceptance --strict` passes.
- [x] 2.2 Add `catalog-lineage` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.
      Done when the two binding tests pass for it.

## 3. Verification

- [x] 3.1 Run the new and neighbouring tests: `tests/unit/di_effect_governance/` and
      `tests/integration/di_effect_governance/`. Done when all pass.
- [x] 3.2 Break each new test's subject and confirm its test fails, then restore: a register path
      that PUTs before refusing, for each refusal; `openmetadata-ingestion` added to an extra; an
      empty import scan; an event built with a different run identifier. Done when each mutation
      fails its named test.
- [x] 3.3 Run the repository's own checks on the Change's files: `mise run fix`, Ruff, Prettier,
      markdownlint. Done when each reports no change.

## 4. The review's findings

An independent review read the whole Change before the archive: eleven findings, two blocking.

- 1 (blocking) The proposal said no test compared the run identifiers; the Collector service test
  does, outside the proof. Answered: the proposal says so, and says the package still accepts a
  caller's different identifier.
- 2 (blocking) The proposal said the OpenMetadata service tests run under `nox -s services`; the
  session leaves them out unless named. Answered in the proposal and design D1.
- 3 (advisory) "Send nothing" was proved for the unknown tier only. Answered: the test is
  parametrized over the missing-columns entry too.
- 4 (advisory) An empty import scan passed. Answered: the test asserts the scan found the package's
  modules.
- 5 (advisory) The design claimed any import or declaration fails the test. Answered: D3 names the
  static forms it reads and the two it does not.
- 6 (advisory) The run-identifier scenario's WHEN assumed its conclusion, and the test's comment
  claimed no literal. Answered: the WHEN names the event context, the comment is corrected, and D4
  states what the test does not prove.
- 7 (advisory) The service acceptance lines name tests no gate runs. Recorded in D1; not changed.
- 8 (advisory) The no-namespace scenario named a neighbouring test. Answered: removed from the line.
- 9 (advisory) The tier scenario's GIVEN (`silver` with `Finance`) was never built. Answered: the
  tier test builds it.
- 10 (advisory) Tasks 3.2 and 3.3 and this section were open. Answered here.
- 11 (advisory) Two requirement clauses have no scenario: no access rule of OpenMetadata is
  evaluated, and no placeholder namespace. Not changed: the binding rule asks for a test per
  scenario, and adding scenarios for these is a change to the capability's promises, left to its
  own Change.

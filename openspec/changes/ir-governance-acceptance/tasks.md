# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Write the delta with one REMOVED requirement ("No Wrapper Empire Around Selected Frameworks", with its reason and migration to `layer-direction`) and four MODIFIED requirements carrying their full text, their scenarios, and one acceptance line per scenario. Completion: `openspec validate ir-governance-acceptance --strict` passes and each block names the mechanism it binds.
- [x] 1.2 Rewrite the execution-IR scenario so its last clause is the contract property the repository proves, and record in the design what is not asserted. Completion: the scenario names the seven kinds, a missing kind reported, and the kinds kept beside the semantic formats.

## 2. The tests that falsify each clause

- [x] 2.1 `test_the_target_declares_exactly_the_seven_execution_artifact_kinds`: the tuple equals transition, ingest, warehouse-execution, python-compute, quality, metadata-emission, service-projection in that order. Fails if a kind is renamed, dropped, or added.
- [x] 2.2 `test_a_target_missing_an_execution_artifact_is_reported`: a contract without `quality` reports `missing execution artifacts: quality`. Fails if the validator stops reporting, or names another kind.
- [x] 2.3 `test_a_non_substrait_logical_artifact_is_reported`: a target whose logical artifact is `duckdb.logical` reports `Substrait must remain a logical query artifact`.
- [x] 2.4 `test_a_non_native_warehouse_execution_artifact_is_reported`: a target whose warehouse execution artifact is `substrait.execution` reports `DolphinDB execution must use DolphinDB-native artifacts`.
- [x] 2.5 `test_every_role_membrane_states_its_full_record`: every selected membrane's inputs, outputs, obligations, fallback path, warm alternate, cold-exit substrate, forbidden ownership, and deletion test are non-empty.
- [x] 2.6 `test_key_order_does_not_change_the_digest`: two payloads differing only in nested key insertion order produce byte-identical stored texts, equal digests, the digest `cas_hash` returns, sorted nested keys in the text, and the same parse-back payload.
- [x] 2.7 Give every scenario of the capability its `- Acceptance:` line naming the tests above or the existing ones, and add `ir-governance` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Completion: the spec-acceptance tests pass.

## 3. Verification

- [x] 3.1 Mutation pass, one at a time, each reverted: add an execution kind; make the validator ignore a missing kind; remove the logical-artifact check; remove the warehouse execution check; empty a membrane's warm alternate; serialize the digest without `sort_keys`; store the text without `sort_keys`; compute the digest with md5. Each mutation fails exactly its expected test and no other, and none moves two tests.
- [x] 3.2 `mise run fix` exits 0 and `mise run check` passes its four sessions.
- [ ] 3.3 `openspec validate ir-governance-acceptance --strict` and `openspec validate --specs --strict` pass.

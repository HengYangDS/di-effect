# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Write the delta with all seven requirements restated whole, every scenario carrying its `- Acceptance:` line from the design's map. Completion: `openspec validate research-lake-acceptance --strict` passes.
- [x] 1.2 Add `research-lake` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Completion: the specification-acceptance tests pass with the new capability bound.

## 2. The tests that falsify each clause

- [x] 2.1 `test_a_second_catalog_is_reachable_without_a_code_change` in `tests/integration/di_effect_data/test_ducklake_dataset.py`: a second SQLite catalog and data directory created under the test's temporary directory are attached, written to, and read through the module's public functions. Fails if any catalog, path, or alias is taken from a compiled value.
- [x] 2.2 `test_a_replaced_day_holds_only_the_new_rows` in the same module: a seeded dataset has one day replaced through the runner; that day holds exactly the new rows and every other day is unchanged. Fails if the replacement appends, deletes the wrong day, or touches another day.
- [x] 2.3 `test_a_row_outside_the_named_partitions_is_refused` in the same module: replacing a day with rows that include an unnamed day raises naming the partition column, and the dataset is unchanged. Fails if the guard is skipped or rows are written before it.
- [x] 2.4 `test_two_replacements_of_one_dataset_do_not_both_commit` in `tests/integration/di_effect_data/test_ducklake_conflict.py`: two processes each hold a raw transaction that replaces a different empty partition and commit together; one commits, the other is refused with a conflict, and only the winner's partition holds rows. Fails if DuckLake admits both or the replacement does not stage a conflicting change.
- [x] 2.5 `test_the_losing_runner_reads_the_winners_state_on_retry` in the same module: two processes run a read-and-write through the runner, each recording how many marker rows it saw; both commit, one on its second attempt, and the second attempt's record includes the other's marker. Fails if the retry does not begin a fresh transaction or reuses the first attempt's read.
- [x] 2.6 `test_an_exhausted_runner_leaves_no_row_of_its_work` in the same module: a one-attempt runner whose commit is refused after the winning writer committed raises naming its attempt count, and the dataset holds neither its marker row nor a rewritten value. Fails if a refused transaction leaves any effect.
- [x] 2.7 Strengthen the snapshot tests: `test_snapshots_map_rows_to_records` in `tests/unit/di_effect_data/io/storage/test_ducklake_storage.py` requires the version order in the query, and `test_an_earlier_snapshot_is_unchanged_by_a_later_write` requires the listed history to be ordered at each step. Fails if the order clause is dropped.
- [x] 2.8 Create the `ducklake` session's SQLite catalog in WAL mode in `noxfile.py`, so one transaction's commit can run while another is open, as the ordered conflict tests require. Completion: the full acceptance module set passes against the session-created catalog.

## 3. Verification

- [x] 3.1 Mutation pass, one at a time, each reverted: the ten mutations of the design, each failing the test or tests the design names.
- [x] 3.2 `mise run fix` exits 0; `mise run check` passes its four sessions; `nox -s ducklake` runs every DuckLake test with none skipped.
- [x] 3.3 `openspec validate research-lake-acceptance --strict` and `openspec validate --specs --strict` pass.
- [x] 3.4 Answer the independent review: assert the conflict text in both refusal tests, pin the time-read's values, scope the small-dataset file check to the whole data directory, count every data file, reap timed-out children in the multi-process tests, escape the session's SQL paths, and correct the scenario counts and the file-test sentence in the proposal and design.

# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Write the delta with all eleven requirements restated whole, every scenario carrying its `- Acceptance:` line from the design's map. Completion: `openspec validate archive-lake-acceptance --strict` passes.
- [x] 1.2 Add `archive-lake` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Completion: the specification-acceptance tests pass with the new capability bound.

## 2. The tests that falsify the unobserved clauses

- [x] 2.1 `test_a_day_whose_order_is_not_a_key_is_refused` in `tests/unit/di_effect_data/io/storage/archive/test_export.py`: a source whose digest refuses one day makes the export fail naming that day; no partition directory and no manifest are written. Fails if the refusal is swallowed or anything is staged.
- [x] 2.2 `test_a_hive_read_types_the_partition_column_as_a_date` in the same module: two exported days read with `hive_partitioning = true` type the partition column as `DATE`, and a filter on one date returns only that day's rows. Fails if the directory name is not `<partition column>=<yyyy-MM-dd>`.

## 3. Verification

- [x] 3.1 Mutation pass, one at a time, each reverted: the ten mutations of the design, each failing the test or tests the design names.
- [ ] 3.2 `mise run fix` exits 0; `mise run check` passes its four sessions; the archive tests run with none skipped.
- [ ] 3.3 `openspec validate archive-lake-acceptance --strict` and `openspec validate --specs --strict` pass.
- [ ] 3.4 Answer the independent review in code or in this Change's design before the archive.

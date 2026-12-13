# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Write the delta with all eleven requirements restated whole, every scenario carrying its `- Acceptance:` line from the design's map. Completion: `openspec validate archive-lake-acceptance --strict` passes.
- [x] 1.2 Add `archive-lake` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Completion: the specification-acceptance tests pass with the new capability bound.

## 2. The tests that falsify the unobserved clauses

- [x] 2.1 `test_a_day_whose_order_is_not_a_key_is_refused` in `tests/unit/di_effect_data/io/storage/archive/test_export.py`: a source whose digest refuses one day makes the export fail naming that day; no published partition directory and no manifest are written. Fails if the refusal is swallowed or a partition is published.
- [x] 2.2 `test_a_hive_read_types_the_partition_column_as_a_date` in the same module: two exported days read with `hive_partitioning = true` type the partition column as `DATE`, and a filter on one date returns that day's row count and earliest timestamp. Fails if the partition column is not typed as a date or the filter returns other rows; the exact `<partition column>=<yyyy-MM-dd>` name is bound by `test_a_partition_directory_is_named_with_an_iso_date`, not by this test.
- [x] 2.3 `test_a_failure_while_publishing_leaves_the_manifest_unchanged` in the same module: a target path that cannot be replaced makes the export fail after staging, and the manifest keeps its bytes. Fails if the manifest is written before the partitions it names are in place.

## 3. Verification

- [x] 3.1 Mutation pass, one at a time, each reverted: the mutations of the design, each failing the test the design names.
- [x] 3.2 `mise run fix` exits 0; `mise run check` passes its four sessions; the archive tests run with none skipped.
- [x] 3.3 `openspec validate archive-lake-acceptance --strict` and `openspec validate --specs --strict` pass.
- [x] 3.4 Answer the independent review in code or in this Change's design before the archive.

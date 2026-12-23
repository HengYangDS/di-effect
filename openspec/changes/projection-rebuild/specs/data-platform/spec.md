## ADDED Requirements

### Requirement: A Warehouse Projection Is Rebuilt By A Full Scan Of The Lake

A warehouse projection MUST be rebuilt by warming back every day the lake export manifest lists for the table, up to the manifest's latest day, at the current state or a pinned snapshot. Each day whose recorded mark differs MUST be loaded and its read-back verified before the mark is recorded, a day whose mark matches MUST be skipped, and a rebuild MUST NOT write to the lake.

#### Scenario: a rebuild loads every exported day and records its mark

- GIVEN a lake holding exported days and a projection holding no mark for them
- WHEN the projection is rebuilt
- THEN every listed day MUST be loaded, verified and recorded
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_rebuild_loads_every_exported_day

#### Scenario: a second rebuild skips every day

- GIVEN a rebuild recorded every day's mark
- WHEN the rebuild runs again
- THEN no day MUST be loaded and every day MUST be reported unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_second_rebuild_skips_every_day

#### Scenario: a lake listing no day for the table rebuilds nothing

- GIVEN a catalog without the export manifest, or one whose manifest lists no day for the table
- WHEN the projection is rebuilt
- THEN the result MUST be empty and the target MUST be untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_lake_listing_no_day_rebuilds_nothing

#### Scenario: a pinned snapshot pins the rebuild

- GIVEN a later export exists after the pinned snapshot
- WHEN the projection is rebuilt at that snapshot
- THEN the manifest and the rows MUST be read at the snapshot and the later day MUST not be loaded
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_pinned_snapshot_pins_the_rebuild

#### Scenario: a read-back that stamps differently is refused and not recorded

- GIVEN a target whose read-back stamps differently from the manifest
- WHEN the projection is rebuilt
- THEN it MUST raise `LakeError` and record no mark
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py::test_a_read_back_that_stamps_differently_is_refused_and_not_recorded

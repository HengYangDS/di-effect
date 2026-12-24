## ADDED Requirements

### Requirement: Retirable Warehouse Partitions Are Dropped Only After Reconciliation

A warehouse partition past the service window MUST be dropped from the warehouse only when the retirement decision marks it retirable from the warehouse stamp its rows carry, and its rows MUST stamp the same again just before the drop; a day that changed in between MUST be held as `source_changed` and MUST NOT be dropped. The drop MUST fail when the warehouse still holds rows for the day, and the days a retirement reports as deletable MUST be the days it dropped.

#### Scenario: exported partitions past the window are dropped from the warehouse

- GIVEN days exported to the lake and reconciled with the export manifest, held in the warehouse past the service window
- WHEN the warehouse is retired
- THEN the days MUST be dropped from the warehouse and MUST be reported deletable
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_retire_drops_exported_days_past_the_window

#### Scenario: partitions inside the service window are kept

- GIVEN a warehouse holding days exported and inside the service window
- WHEN the warehouse is retired
- THEN the days MUST stay in the warehouse and MUST be held as `in_window`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_retire_keeps_days_inside_the_window

#### Scenario: a day that changed before its drop is kept

- GIVEN a day retirable at the decision whose warehouse rows gain rows before the drop
- WHEN the warehouse is retired
- THEN the day MUST be held as `source_changed` and MUST NOT be dropped
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_retire_keeps_a_day_that_changed_before_its_drop

#### Scenario: a day that still holds rows after its drop is refused

- GIVEN the warehouse reports rows remaining for a day after its delete
- WHEN the day is dropped
- THEN the drop MUST raise `LakeError`
- Acceptance:
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_drop_day_refuses_a_day_that_still_holds_rows

#### Scenario: the drop deletes the day and reads the table back

- GIVEN a DolphinDB lake source bound to its table
- WHEN one day is dropped
- THEN the day's rows MUST be deleted and the table read back for the day
- Acceptance:
  tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py::test_drop_day_deletes_the_day_and_reads_it_back

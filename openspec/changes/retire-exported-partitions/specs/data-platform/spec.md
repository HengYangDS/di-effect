## ADDED Requirements

### Requirement: Exported Warehouse Partitions Retire Only After Reconciliation

A warehouse partition past the service window MUST be reported retirable only when the lake export manifest holds a revision for its day, the warehouse partition's stamp equals the latest revision's stamp, and the lake rows still stamp as that revision. Every other held partition MUST be held with its reason: inside the window, not exported, changed in the warehouse, or disagreeing with the lake. A partition inside the window MUST be held as `in_window` whatever the manifest says.

#### Scenario: an exported partition past the window is retirable

- GIVEN a day was exported to the lake and the warehouse partition still carries the exported stamp
- WHEN the retirement decision is taken past the service window
- THEN the day MUST be retirable and no partition MUST be held
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_an_exported_partition_past_the_window_is_retirable

#### Scenario: a partition inside the service window is held

- GIVEN a held partition on a day after the last day past the service window, exported or not, and a catalog without the export manifest
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `in_window`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_a_partition_inside_the_service_window_is_held

#### Scenario: an unexported partition is held

- GIVEN a held partition whose day the export manifest holds no revision for
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `not_exported`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_an_unexported_partition_is_held

#### Scenario: a warehouse partition changed since its export is held

- GIVEN a held partition whose stamp differs from the latest revision's stamp
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `source_changed`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_a_warehouse_partition_changed_since_export_is_held

#### Scenario: a lake partition disagreeing with the manifest is held

- GIVEN a held partition whose warehouse stamp matches the latest revision while the lake rows no longer stamp as that revision
- WHEN the retirement decision is taken
- THEN the day MUST be held with reason `lake_mismatch`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py::test_a_lake_partition_disagreeing_with_the_manifest_is_held

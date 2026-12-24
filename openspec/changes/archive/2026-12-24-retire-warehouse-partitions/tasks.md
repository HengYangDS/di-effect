# Tasks

## 1. Stamp and drop

- [x] 1.1 Add `source_day_stamp` in `di_effect_data.io.storage.lakehouse.export`. Done when the lakehouse tests pass.
- [x] 1.2 Add `DolphinDbLakeSource.drop_day` that deletes one day's rows and refuses rows still present. Done when the connector tests pass.
- [x] 1.3 Add `retire_exported_partitions` in `di_effect_data.io.storage.lakehouse.retirement` that stamps the held days, decides, re-stamps and drops each deletable day. Done when the retirement tests pass.

## 2. Specs, docs and verification

- [x] 2.1 Write the `data-platform` delta adding the requirement and its acceptance tests. Done when `openspec validate --strict` passes.
- [x] 2.2 Document the apply step in the DuckLake research zone guide. Done when the docs gates pass.
- [x] 2.3 Run the lakehouse and connector tests, types, Ruff and the docs gates. Done when all pass.

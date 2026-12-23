# Tasks

## 1. Rebuild step

- [x] 1.1 Add `rebuild_projection` in `di_effect_data.io.storage.lakehouse.warmback`, warming back every listed day up to the manifest's latest day. Done when the unit tests pass.

## 2. Specs and verification

- [x] 2.1 Write the `data-platform` delta adding the requirement and its acceptance tests. Done when `openspec validate` passes.
- [x] 2.2 Run the lakehouse tests, types, Ruff and the docs gates. Done when all pass.

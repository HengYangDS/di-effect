# Tasks

## 1. Shared DolphinDB table scaffolding

- [x] 1.1 Add `dolphindb/table.py` with the inline client protocol, the script constants, the
      common kind-to-types table and the `DolphinDbTable` and `DolphinDbTableSource` base classes.
      Done when `archive.py` and `lakehouse.py` import them and hold no duplicate `describe`,
      `partitions`, column-type lookup or location binding.
- [x] 1.2 Rebuild `DolphinDbArchiveSource`, `DolphinDbLakeSource` and `DolphinDbWarmBackTarget` on
      the base classes, each source keeping its own `_type_problems` and `_error`. Done when the
      scripts, params and error messages the connector unit tests pin are unchanged.

## 2. Shared lakehouse test helpers

- [x] 2.1 Move `FIRST`, `SECOND`, `TODAY` and `MemorySource` into `tests/_lakehouse.py` and import
      them in `test_export.py` and `test_warmback.py`. Done when neither test module defines its
      own day constants or `MemorySource`.

## 3. Verification

- [x] 3.1 Run the lakehouse and DolphinDB connector unit tests and the `lint`, `imports`, `types`
      and `deps` checks. Done when none reports a failure.
- [ ] 3.2 Run the heavy services suite against the stack's DolphinDB. Done when the lakehouse and
      archive service tests pass.
- [x] 3.3 Run `openspec validate lakehouse-scaffolding-cleanups --strict` and
      `ethos lane format --check` on the touched files. Done when neither reports a gap.

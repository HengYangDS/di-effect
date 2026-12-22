# Tasks

## 1. Handover check

- [x] 1.1 Add `di_effect_data.io.storage.archive.handover` with `verify_handover`,
      `ArchiveHandover` and `ArchiveFileIdentity`: read every listed file's inode and SHA-256,
      run `reconcile_archive`, read them again, and report `files_unchanged` and `retirable`.
      Done when the module writes nothing and its unit tests pass.
- [x] 1.2 Add `tests/unit/di_effect_data/io/storage/archive/test_handover.py` covering a clean
      archive, a finding, a file changed during the check and a read-only archive root; name the
      module in `test_frozen.py`. Done when those tests pass.

## 2. Specification and documentation

- [x] 2.1 Write the `archive-lake` delta: add `The archive retires only after a clean handover`
      and modify `The archive lake is frozen` for the package surface. Done when
      `openspec validate archive-handover --strict` and
      `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 2.2 State the retirement condition and the check in
      `docs/guides/data-platform/archive-lake.md`. Done when the guide names `verify_handover`
      and `retirable`.

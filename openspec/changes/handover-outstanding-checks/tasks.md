# Tasks

## 1. Handover outstanding checks

- [x] 1.1 Add `unexpected` and `unmigrated` to `ArchiveHandover`; make `verify_handover` take `migrated_days` and derive `retirable` from reconciliation, unchanged files, no unexpected entry and no unmigrated day. Done when the handover unit tests pass.
- [x] 1.2 Update the archive-lake guide's retirement section. Done when the docs gates pass.

## 2. Specs and verification

- [x] 2.1 Write the `archive-lake` delta restating the clean-handover requirement with the new scenarios and acceptance tests. Done when `openspec validate handover-outstanding-checks --strict` and `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 2.2 Run the archive unit tests, Ruff, and the docs gates. Done when all pass.

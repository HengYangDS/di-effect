# Tasks: P0 Gate Recovery and Documentation Alignment

---

## Status

- State: archived
- Progress: 14/14 completed
- Last Updated: 2026-03-24

---

## Completed Work

---

## Change Preparation

- [x] 1.1 Create proposal.
- [x] 1.2 Create spec delta.
- [x] 1.3 Capture technical design for manifest-scoped changed-only recovery.

---

## 2. Gate Recovery

- [x] 2.1 Fix `tier_dependencies.toml` plan candidates path.
- [x] 2.2 Fix duplicate import in `run_autonomy_foundation_rollout.py`.
- [x] 2.3 Normalize horizontal rule style in docs files.
- [x] 2.4 Batch-commit 664 accumulated files.
- [x] 2.5 Preserve changed-only BOM scope by reusing the changed-files manifest
  contract when inline argv limits are exceeded.

---

## 3. Code Quality Fix

- [x] 3.1 Fix pydoclint DOC107/DOC110 in `openspec_archive_layout.py`.
- [x] 3.2 Add regression tests for manifest-scoped BOM fallback and policy
  manifest emission.

---

## 4. Documentation Alignment

- [x] 4.1 Update bp-008 with gate regression and recovery record.
- [x] 4.2 Update bp-016 with post-acceptance regression note.

---

## 5. Verification

- [x] 5.1 Confirm targeted unit tests for the recovery path pass.
- [x] 5.2 Confirm `run_policy --mode fast --changed-only` passes.

# Tasks: Optimize pre-commit file-scoped execution

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-28

---

## Completed Work

---

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in [OpenSpec quality-oriented spec group](../../../specs/README.md#quality-oriented)
- [x] 1.3 Capture technical approach in `design.md`

---

## 2. Hook Fast Path

- [x] 2.1 Prefer explicit file-scoped execution for non-overlapping staged changes in `.githooks/pre-commit`
- [x] 2.2 Fall back to staged-index execution when staged paths have unstaged edits or platform argv limits make file-scoped mode unsafe
- [x] 2.3 Keep the changed-files manifest aligned after hook auto-fixes stage extra paths
- [x] 2.4 Emit explicit mode logs for fast-path versus fallback execution

---

## 3. Validation

- [x] 3.1 Add test coverage for staged and unstaged overlap detection plus Windows argv-limit fallback behavior

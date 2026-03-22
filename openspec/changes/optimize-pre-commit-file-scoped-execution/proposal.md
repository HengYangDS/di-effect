# Proposal: Optimize pre-commit file-scoped execution

## Intent

Reduce pre-commit wall-clock time for staged changes by preferring explicit file-scoped execution when it is safe, while preserving staged-index correctness when staged and unstaged paths overlap.

---

## Scope

In scope:

- `.githooks/pre-commit`
  - Prefer `pre_commit ... --files <staged paths>` for non-overlapping staged changes.
  - Fall back to staged-index execution when staged paths also have unstaged working-tree edits.
  - Keep changed-files manifest aligned after hook auto-fixes stage extra paths.
  - Emit explicit mode logs so operators can see whether fast path or fallback path was used.
- `tests/unit/scripts/test_pre_commit_hook.py`
  - Add coverage for staged/unstaged overlap detection.

Out of scope:

- Pre-push scheduling or CI pipeline redesign.
- Relaxing repository policy gates.

---

## Approach

Add a safe file-scoped fast path in the pre-commit hook runtime. The hook will continue to serialize git-critical sections and preserve existing autofix restaging behavior, but it will stop paying the full staged-index execution cost when the target set can be expressed directly as file arguments.

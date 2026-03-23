# Tasks: Optimize pre-commit file-scoped execution

- [ ] Prefer explicit file-scoped execution for non-overlapping staged changes in `.githooks/pre-commit`
- [ ] Fall back to staged-index execution when staged paths have unstaged edits
- [ ] Keep changed-files manifest aligned after hook auto-fixes
- [ ] Emit explicit mode logs for fast-path vs fallback
- [ ] Add test coverage for staged/unstaged overlap detection

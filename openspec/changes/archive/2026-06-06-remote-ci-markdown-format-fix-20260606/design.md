# Design: Remote CI Markdown Format Fix

---

## Context

Remote GitLab docs checks evaluate the pushed branch diff. When multiple local closeouts are pushed
together, archive files created before the latest task can still appear in that remote diff even if
the current task worktree's docs check only covered its own files.

## Decision

Apply the canonical repository markdown formatter to each failing live/archive OpenSpec markdown
file and add document-lifecycle proof coverage for that remote changed-scope behavior.

The fix does not add a new formatter, ignore rule, or CI exception. The existing docs gate remains
the authority.

## Proof

Proof uses:

- `di-effect docs check fast` over the flagged files and this change's OpenSpec files
- `di-effect repo openspec official validate remote-ci-markdown-format-fix-20260606 --strict`
- `di-effect policy run --profile fast-cached --working-tree-scope`

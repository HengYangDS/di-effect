# Design: CLI Cyclopts OpenSpec Artifact Paths Push Fix

---

## Decision

This is a proof-surface correction only. The migrated command and registry binding from the prior
commit are retained unchanged. The missed file is the policy-loader snapshot:

```text
tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py
```

That snapshot proves `.config/tooling/repo/cli_framework.toml` is loaded into runtime constants with
the same pilot command tuple that the interface checker consumes.

## Boundary

The local pre-push changed-tests gate caught the omission before publication. This fix keeps the
repair in a linked task worktree and does not rewrite the accepted migration commit.

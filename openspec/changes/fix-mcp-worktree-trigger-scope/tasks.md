# Tasks: Fix MCP worktree trigger scope

---

## Status

- State: in-progress
- Progress: 11/14 completed
- Last Updated: 2026-05-14

---

## Implementation

- [x] 1. Make task-worktree MCP venv preparation explicit behind `--mcp-ensure-venv`.
- [x] 2. Gate post-checkout MCP repair to existing repo-local config targets.
- [x] 3. Scrub inherited local Python and missing CA path environment variables for post-create
  child commands.
- [x] 4. Split task-worktree post-create command execution into concrete responsibility modules.
- [x] 5. Allow evidence-only decision ledger reference repair without a semantic version bump.
- [x] 6. Filter platform-inapplicable requirement marker rows before repo-owned pip installs.
- [x] 7. Seed registry fixtures in the remaining decision authoring and quality tests.
- [x] 8. Filter platform-inapplicable requirement marker rows in root launcher host-env repair.
- [x] 9. Add surface coverage that rejects unregistered task-worktree post-create modules.

---

## Validation

- [x] 10. Run focused unit coverage for MCP trigger scope, decision fixtures, decision version
  guard,
  and requirements marker filtering.
- [x] 11. Run docs warning checks, policy, and local test gates.

---

## Closeout

- [ ] 12. Integrate the docs line-break repair and verify remote CI.
- [ ] 13. Archive this OpenSpec change after live specs sync and remote CI is green.
- [ ] 14. Unlock and close out the residual
  `task/fix-mcp-post-create-and-decision-fixtures-handoff-20260514-123744` worktree, then rerun
  `di-effect repo task-branch audit-closeout`.

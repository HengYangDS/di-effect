# Tasks: Harden decision governance mechanics

---

## Status

- State: archived
- Progress: 14/14 completed
- Last Updated: 2026-05-14

---

## Implementation

- [x] 1. Extend repository JSON Schema fallback validation for `const`, `minItems`, and
  `additionalProperties: false`.
- [x] 2. Validate the ADR/DEC family registry against its tracked schema during decision artifact
  planning.
- [x] 3. Validate the generated decision-record manifest against its tracked schema before artifact
  sync passes.
- [x] 4. Validate staleness, drift, and spot-check JSON report payloads against tracked report
  schemas before writing.
- [x] 5. Persist decision staleness, drift radar, and spot-check evidence under
  `var/reports/governance/` from the docs policy slice.
- [x] 6. Project ADR/DEC registry family mechanics into the generated decision manifest.
- [x] 7. Expose render-free repo-local MCP config target path discovery.
- [x] 8. Make task closeout active OpenSpec review count branch-owned changed OpenSpec changes
  instead of every active change visible in the worktree.
- [x] 9. Report git stash entries through the backup/residual artifact gate and remove stash from
  task-worktree retirement guidance.
- [x] 10. Refresh affected generated DocOS artifacts.

---

## Validation

- [x] 11. Run focused unit tests for decision reports, decision artifacts, policy docs, and MCP
  target discovery.
- [x] 12. Run ADR/DEC generated artifact and schema checks.
- [x] 13. Run changed-scope policy.

---

## Closeout

- [x] 14. Archive the OpenSpec change after integration when the live specs are synced.

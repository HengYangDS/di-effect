# Tasks: Harden decision governance mechanics

---

## Status

- State: in-progress
- Progress: 8/9 completed
- Last Updated: 2026-05-14

---

## Implementation

- [x] 1. Extend repository JSON Schema fallback validation for `const`, `minItems`, and
  `additionalProperties: false`.
- [x] 2. Validate the ADR/DEC family registry against its tracked schema during decision artifact
  planning.
- [x] 3. Validate the generated decision-record manifest against its tracked schema before artifact
  sync passes.
- [x] 4. Persist decision drift radar evidence to `var/reports/governance/decision-drift-radar.json`
  from the docs policy slice.
- [x] 5. Make task closeout active OpenSpec review count branch-owned changed OpenSpec changes
  instead of every active change visible in the worktree.
- [x] 6. Report git stash entries through the backup/residual artifact gate and remove stash from
  task-worktree retirement guidance.
- [x] 7. Refresh affected generated DocOS artifacts.

---

## Validation

- [x] 8. Run focused unit tests, ADR/DEC checks, and changed-scope policy.

---

## Closeout

- [ ] 9. Archive the OpenSpec change after integration when the live specs are synced.

# Tasks: CLI Cyclopts Backup Residue Leaf Migration

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Confirm current callable implementation, registry binding, help lock, and backup-residue
  behavior boundary.
- [x] 0.2 Add OpenSpec runtime-readiness delta for backup-residue leaf pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.check.artifacts.backup-residue` through a Cyclopts app binding while
  preserving existing backup and runtime residue behavior.
- [x] 1.2 Declare `repo.check.artifacts.backup-residue` as a bounded Cyclopts pilot command.
- [x] 1.3 Update command registry, framework policy, config wiring proof, root-issue contract, and
  pilot/catalog tests.
- [x] 1.4 Refresh the tracked CLI help contract lock after the intentional help surface change.

## Validation

- [x] 2.1 Run focused command, registry, CLI framework, help, smoke, and backup-residue checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

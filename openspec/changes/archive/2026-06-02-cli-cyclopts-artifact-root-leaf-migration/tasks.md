# Tasks: CLI Cyclopts Artifact Root Leaf Migration

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

---

## Change Preparation

- [x] 0.1 Confirm current Typer implementation, registry binding, help lock, and artifact-root
  behavior boundary.
- [x] 0.2 Add OpenSpec runtime-readiness delta for artifact-root leaf pilot expansion.

## Implementation

- [x] 1.1 Migrate `repo.check.artifacts.root` through a Cyclopts app binding while preserving the
  existing root-artifact policy behavior.
- [x] 1.2 Declare `repo.check.artifacts.root` as a bounded Cyclopts pilot command.
- [x] 1.3 Update command registry, framework policy, config wiring proof, and pilot/catalog tests.
- [x] 1.4 Refresh the tracked CLI help contract lock after the intentional help surface change.

## Validation

- [x] 2.1 Run focused command, registry, CLI framework, help, smoke, and artifact-root checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, and changed-scope policy gates before archive and
  closeout.

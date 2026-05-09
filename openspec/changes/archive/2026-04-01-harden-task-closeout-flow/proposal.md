# Proposal: Harden task closeout flow

---

## Why

The local-first task lifecycle already has guarded primitives for integration, worktree retirement,
and ref preservation, but they are split across separate commands. The existing residue audit also
focuses on sibling and temp leftovers instead of the active `task/*` worktrees and local task refs
that operators actually need to close out.

That gap is what lets local residue accumulate: landed clean task worktrees, landed ref-only task
branches, and dirty unfinished worktrees all stay in the same namespace without one explicit audit
surface or one explicit closeout command. The result is manual triage, repeated branch scans, and
stale local task refs that no longer add delivery value.

---

## What Changes

In scope:

- add one explicit local task-closeout audit surface that classifies `task/*` worktrees and local
  task refs by closeout state and recommends the canonical next command
- add one explicit local task-closeout command that composes integration with guarded worktree
  retirement or ref-only archival according to the stated branch condition
- update operator docs to make the new closeout flow the default local/offline finish path while
  retaining the lower-level helper commands

Out of scope:

- force-deleting dirty task worktrees or uncommitted changes
- changing remote review publication flow or adding implicit remote writes
- replacing the existing low-level integration, retirement, or ref-archive commands

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local task-branch closure MUST expose one explicit audit
  surface and one explicit closeout surface that classify task worktrees and local task refs, then
  reuse the existing local integration and cleanup helpers without hidden remote writes;
  facet:lifecycle=closeout; facet:surface=git-scripts,docs

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/audit.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/closeout.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/audit_task_closeout.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/cli/closeout_task_branch.py
    ```

  - `tests/unit/di_effect_tooling/repo/task_closeout/test_audit.py`
  - `tests/unit/di_effect_tooling/repo/task_closeout/test_closeout.py`
  - `tests/unit/di_effect_tooling/repo/task_closeout/cli/test_audit_task_closeout.py`
  - `tests/unit/di_effect_tooling/repo/task_closeout/cli/test_closeout_task_branch.py`
  - `docs/onboarding/contributing.md`
  - `docs/guides/reference/ide-tooling.md`
  - `docs/guides/reference/runbook-registry.md`
  - `docs/guides/reference/runbook-registry.md`

- Interfaces, migrations, or operational risks:

  - low risk; the change adds explicit local-first operator surfaces and keeps existing low-level
    commands intact

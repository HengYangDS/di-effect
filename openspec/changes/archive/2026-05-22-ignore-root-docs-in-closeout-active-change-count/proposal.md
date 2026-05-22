# Proposal: Ignore Root Docs In Closeout Active Change Count

---

## Why

Task closeout audit uses changed `openspec/changes/**` paths to decide whether a task branch needs
manual scope review for multiple active changes. The current path parser treats direct workflow docs
such as `openspec/changes/README.md` and `openspec/changes/template.md` as active change names,
which blocks otherwise narrow closeout batches that only update workflow docs plus archived
evidence.

---

## What Changes

In scope:

- Count only paths inside `openspec/changes/<slug>/...` as active change directories.
- Continue ignoring `openspec/changes/archive/...` when computing active change scope.
- Add unit coverage for direct root workflow docs under `openspec/changes/`.

Out of scope:

- Changing task execution reconciliation.
- Changing archive layout or live-spec diff behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=task-closeout-active-change-paths; reuse=extend; change=task closeout
  active-change review ignores direct root workflow docs under `openspec/changes/`

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_closeout/audit.py`
  - `tests/unit/di_effect_tooling/repo/task_closeout/test_audit.py`
  - `openspec/specs/change-lifecycle/spec.md`

- Interfaces, migrations, or operational risks:

  - No command surface change.
  - The review gate remains conservative for real active change directories.

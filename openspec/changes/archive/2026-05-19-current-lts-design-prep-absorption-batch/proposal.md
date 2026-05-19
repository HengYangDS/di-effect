# Proposal: Current LTS Design-Prep Absorption Batch

---

## Why

The global execution capsule now selects a bounded design-prep slice after the governance and
capability rails report landed current-LTS status. The first queued design-fact slices are live
operations, OpenSpec, rules, and skills surfaces whose current authority already exists in dev.

This change closes those design-fact slices through tracked resolution policy rather than copying
branch-local quarry files or deleting the retained design-prep worktree.

---

## What Changes

In scope:

- Add filtered design-prep resolution decisions for current-LTS operations docs, OpenSpec, rules,
  and skills design facts.
- Prove the filtered rules close useful design facts without swallowing py36 candidate
  implementation slices.
- Keep the retained design-prep worktree read-only and locked for future-planning quarry use.

Out of scope:

- No mutation of `/Users/yheng/projects/di-effect-task-kernel-convergence-design-prep`.
- No absorption of py36 candidate package or test implementations in this batch.
- No P312 or target backend execution enablement.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-resolution-policy; reuse=extend;
  change=current-LTS design-fact owner-surface batches close through filtered tracked resolutions
  while py36 candidate implementation slices remain queued; facet:rail=governance,capability

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_resolutions.py`
  - `di-effect repo task-branch design-prep-slices`
  - `di-effect repo autonomy execution-capsule`

- Interfaces, migrations, or operational risks:

  - The slice queue changes because previously queued design facts become `closed_absorbed`.
  - Remaining py36 candidate slices stay visible as current-LTS implementation work; this change
    does not claim they are implemented or deferred.

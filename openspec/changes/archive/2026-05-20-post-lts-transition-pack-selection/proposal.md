# Proposal: Post-LTS Transition Pack Selection

---

## Why

The Python 3.12 floor is now active, but the retained design-prep worktree still contains 302
post-LTS entries. As of 2026-05-20, the global capsule exposes the count, not the next bounded
transition candidate, so agents fall back to long prompt history when deciding where to resume.

This change turns the deferred pack ledger into a deterministic transition selector. The selector
keeps deferred material out of current support claims while making the next post-LTS work package,
task branch, prerequisites, and evidence refs machine-readable.

---

## What Changes

In scope:

- Add deterministic transition rank, candidate id, suggested task branch, prerequisites, and
  evidence refs to deferred design-prep pack rows.
- Project the selected pack into the global execution capsule and Python 3.12 epoch readiness.
- Keep the projection read-only and bounded so it can drive agent continuation without mutating the
  retained design-prep worktree.

Out of scope:

- Implementing provider execution, target data-engine execution, or Rust hot-path runtime behavior.
- Deleting or modifying the retained design-prep worktree.
- Reintroducing compatibility wrappers or deprecated aliases.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=post-lts-transition-pack-selection; reuse=extend;
  change=execution capsules and epoch readiness must expose one deterministic deferred pack
  candidate with prerequisites and evidence refs; facet:lifecycle_stage=deferred-post-lts

---

## Impact

- Affected code/tests:

  - `di-effect repo task-branch design-prep-deferred-packs`
  - `di-effect repo autonomy execution-capsule`
  - `di-effect repo epoch python312-readiness`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_deferred_packs.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `tests/unit/di_effect_governance/test_python312_epoch.py`

- Interfaces, migrations, or operational risks:

  - JSON payloads gain additive fields only.
  - Selection rank is policy-bearing; tests pin the first candidate so future changes are explicit.

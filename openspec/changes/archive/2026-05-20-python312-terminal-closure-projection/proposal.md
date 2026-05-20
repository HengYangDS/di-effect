# Proposal: Python 3.12 Terminal Closure Projection

---

## Why

The repository has reached the Python 3.12 terminal window: package floors are at 3.12, upper bounds
include 3.14, the retired compatibility boundary is gone, active py36/Pydantic 1 residue is
machine-checked, and design-prep terminal slices report zero entries.

The continuation surfaces still describe that closed queue as incomplete:

- `design_prep_terminal current_lts_closed=false` when the queue has zero entries;
- `design-prep-deferred-evidence` reports `missing` when deferred packs are empty;
- the capsule falls back to generic inspection instead of naming the Python 3.12 epoch switch.

That ambiguity wastes agent cycles and makes the next batch look like another discovery pass. This
change closes the projection gap without mutating the retained design-prep worktree.

---

## What Changes

In scope:

- Treat an empty retained design-prep terminal queue as `current_lts_terminal=true`.
- Report Python 3.12 design-prep deferred evidence as `cleared` when deferred entries and packs are
  both zero.
- Make the global execution capsule select `switch-python312-epoch` when governance/capability
  slices are landed, design-prep current-LTS entries are closed, and no deferred pack remains.
- Add focused tests for empty queue closure, deferred evidence clearing, and capsule next-action
  selection.

Out of scope:

- Deleting or mutating the locked design-prep worktree.
- Claiming provider execution, target backend execution, or Rust runtime execution support.
- Renaming packages or performing physical package topology changes.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=python312-terminal-continuation; reuse=extend; change=the
  execution capsule must express empty current-LTS design-prep closure as a Python 3.12 epoch switch
  action instead of a generic inspection action; facet:lifecycle=coordination,validation;
  facet:surface=cli,json
- `runtime-readiness`: subject=python312-deferred-evidence-closure; reuse=extend; change=Python 3.12
  readiness must distinguish deferred evidence cleared from deferred evidence present;
  facet:lifecycle=runtime,validation; facet:surface=cli,json

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/design_prep/slices.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `packages/di-effect-governance/src/di_effect_governance/epoch/python312.py`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_slices.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `tests/unit/di_effect_governance/test_python312_epoch.py`
  - `openspec/specs/agent-surface-contracts/spec.md`
  - `openspec/specs/runtime-readiness/spec.md`

- Operational risk:

  - The change is projection-only and read-only. It tightens machine-readable continuation state but
    does not perform the epoch switch or delete retained worktrees.

# Proposal: treat-retained-design-prep-as-monitor-state

---

## Why

`di-effect repo autonomy coordination-status` is the compact pre-mutation status surface for agentic
continuation. After the stage 1-6 closeout, the only intentional remaining linked worktree is the
locked `task/kernel-convergence-design-prep` quarry. Its dirty state is expected planning material,
but the status projection as of 2026-05-15 classifies it like an unsafe peer task worktree and
reports attention-required.

That makes the coordination surface noisy and trains agents to treat retained planning context as a
blocker even when the operator explicitly chose to preserve it.

---

## What Changes

In scope:

- Classify dirty `design-prep` worktrees as monitor-only retained planning context.
- Keep dirty non-current task and integration worktrees as attention-required blockers.
- Add focused regression coverage for the retained design-prep status path.

Out of scope:

- Closing, deleting, archiving, or mutating the design-prep worktree.
- Weakening dirty peer blocking for ordinary task or integration worktrees.
- Changing provider authority, OpenSpec lifecycle authority, or mutation-capable governance gates.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=retained-design-prep-monitor-state; reuse=extend;
  change=Autonomy coordination status reports an intentionally retained dirty design-prep worktree
  as monitor state while preserving attention-required blocking for ordinary dirty peer worktrees;
  facet:lifecycle=runtime; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.autonomy.coordination_status`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_coordination_status.py`

- Interfaces, migrations, or operational risks:

  - The command remains read-only.
  - The change narrows only the status severity for the `design-prep` worktree role.
  - Dirty peer worktrees outside that role remain blocking attention items.

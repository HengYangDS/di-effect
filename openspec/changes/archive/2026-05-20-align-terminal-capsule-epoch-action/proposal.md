# Proposal: Align Terminal Capsule Epoch Action

---

## Why

The live agent-surface spec still contains a legacy terminal-posture scenario that says the global
execution capsule must stop at `current-lts-terminal-posture`. Current implementation, tests, and
the newer Python 3.12 epoch scenario all select a governed Python 3.12 epoch transition instead.

Leaving both statements live creates avoidable agent confusion and invites back-and-forth during the
next strict proof cycle. This change aligns the legacy scenario with the implemented epoch action.

---

## What Changes

In scope:

- Update the terminal current-LTS capsule scenario to require `open-python312-epoch-transition`.
- Require the terminal posture to remain autocontinuable and carry the selected queued pack
  candidate when available.

Out of scope:

- Changing the already implemented execution-capsule behavior.
- Changing queued pack ranking policy.
- Deleting the archived extraction evidence worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=terminal-current-lts-capsule-action; reuse=extend;
  change=legacy terminal posture wording must align with the Python 3.12 epoch transition action;
  facet:lifecycle_stage=deferred-post-lts

---

## Impact

- Affected code/tests:

  - `openspec/specs/agent-surface-contracts/spec.md`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`

- Interfaces, migrations, or operational risks:

  - Spec-only cleanup; implementation and focused tests already exercise the epoch action.

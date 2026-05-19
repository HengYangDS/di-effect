# Proposal: Design-Prep Py36 Candidate Absorption

---

## Why

The retained design-prep worktree is intentionally preserved as a planning quarry, but the current
execution capsule still reports queued py36-compatible candidate slices. The remaining candidate set
is not a set of ready implementation files: most paths refer to retired agents, scripts, DocOS, flat
repo helpers, or pre-convergence work-tracking layouts, while current `dev` already owns the LTS
behavior through package-owned control-plane, policy, DocOS, contracts, and runtime packages.

The queue needs a tracked, machine-readable closeout so agents no longer spend context re-triaging
stale retained paths. The closeout must keep the locked design-prep worktree intact and must not
claim post-LTS backend execution.

---

## What Changes

In scope:

- Add filtered design-prep resolution rules for remaining py36 candidate package and test slices.
- Preserve exact-path evidence for current files where retained design-prep content would regress
  live authority.
- Prove the resolution filters close py36 candidates without matching useful design facts, post-LTS
  deferred entries, or no-OpenSpec entries.
- Keep the locked design-prep worktree retained because deferred post-LTS material remains.

Out of scope:

- Copying retained design-prep code into current LTS packages.
- Deleting or mutating the locked `task/kernel-convergence-design-prep` worktree.
- Implementing Python 3.12-only, provider, scheduler, target engine, or backend execution support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-py36-candidate-absorption; reuse=extend;
  change=retained design-prep py36 candidate queues must close through tracked resolution evidence
  and filtered machine-readable accounting before agents advance to the next slice;
  facet:lifecycle=coordination

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_design_prep_resolutions.py`
  - `openspec/specs/control-plane-coordination/spec.md`

- Interfaces, migrations, or operational risks:

  - The design-prep reports change terminal dispositions for retained py36 candidates.
  - The retained design-prep worktree remains locked and preserved.
  - No runtime package API, provider execution, or target backend behavior changes.

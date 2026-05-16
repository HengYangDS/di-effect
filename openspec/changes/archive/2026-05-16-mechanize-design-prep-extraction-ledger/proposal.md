# Proposal: mechanize-design-prep-extraction-ledger

---

## Why

The retained `task/kernel-convergence-design-prep` worktree is intentionally dirty and valuable, but
its 1k+ changed paths are too large for chat-local reasoning. Without a bounded extraction ledger,
agents either ignore it, over-read it, or confuse target-design/P312 quarry material with current
py36+ LTS implementation fact.

---

## What Changes

In scope:

- Add a read-only design-prep extraction ledger that compares the retained design-prep worktree
  against current `dev`.
- Classify each dirty path as already absorbed, useful design fact, py36-compatible candidate,
  post-LTS/P312 deferred material, obsolete/rejected deletion, or manual review.
- Emit a machine-readable coordination report and a compact CLI summary under `repo task-branch`.

Out of scope:

- Applying, merging, deleting, or rewriting the retained design-prep worktree.
- Promoting P312-only package topology or external tool selections to current LTS fact.
- Deciding final absorption of each path without a follow-up OpenSpec change.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-extraction-ledger; reuse=extend;
  change=Retained design-prep worktree gains a bounded read-only extraction ledger for agentic
  continuation and future absorption planning; facet:lifecycle=runtime,validation;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.task_branch.design_prep_ledger`
  - `di_effect_tooling.repo.task_branch.cli.design_prep_ledger`
  - command-plane registry extension for branch workflows
  - focused unit tests for classification and command registration

- Interfaces, migrations, or operational risks:

  - The new command is read-only and writes only a JSON report.
  - The ledger is advisory; absorption still requires normal OpenSpec/task work.

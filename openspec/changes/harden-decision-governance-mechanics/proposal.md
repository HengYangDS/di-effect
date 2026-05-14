# Proposal: Harden decision governance mechanics

---

## Why

ADR and DEC now share generated indexes, manifests, dependency maps, and quality gates, but several
mechanics still allowed drift or local residue to escape review:

- Decision schema files were only checked for presence, not used to validate the registry and
  generated manifest payloads.
- Decision drift radar could run without leaving machine-readable evidence for later review.
- Task closeout counted every active OpenSpec change present in a worktree, including primary-owned
  changes unrelated to the task branch.
- Official task-worktree retirement guidance still named stash as a cleanup path, while repository
  residue policy did not detect existing stash entries.

## What Changes

In scope:

- Validate ADR/DEC family registry and generated decision manifest payloads against tracked schema
  contracts during decision artifact checks.
- Persist decision drift radar JSON evidence in the policy docs slice.
- Make task closeout active-change review scope-aware by using task-branch changes relative to the
  branch merge-base.
- Treat git stash entries as repository residue and remove stash from task-retirement guidance.

Out of scope:

- Reworking ADR/DEC primary record semantics.
- Publishing task or integration branches remotely.
- Cleaning unrelated local worktrees or task branches owned by other agents.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-governance-machine-contracts; reuse=extend; change=decision
  artifact validation enforces tracked ADR/DEC registry and manifest schemas and persists drift
  radar evidence; facet:lifecycle=validation; facet:surface=docs
- `change-lifecycle`: subject=task-closeout-residue-scope; reuse=extend; change=task closeout active
  OpenSpec review is branch-scope aware and stash entries are reported as residue;
  facet:lifecycle=archive; facet:surface=cli

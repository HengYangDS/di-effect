# Proposal: Audit worktree residue

## Why

The repository now depends on one protected primary checkout plus linked `task/*` and integration
worktrees. Cleanup around repo-named sibling directories and temp residue is still mostly ad hoc:
operators can find the obvious leftovers, but they have to manually reconstruct which paths are
protected worktrees, which paths need human review, and which temp directories are safe to delete.

That gap is risky in a multi-agent environment. A conservative audit surface should make the safety
boundary explicit before any deletion happens.

______________________________________________________________________

## What Changes

- add one read-only maintenance CLI that audits repo-named sibling directories and temp residue
- classify registered worktrees as protected using `git worktree list --porcelain`
- classify unregistered git checkouts and other repo-named sibling directories as review-only
  candidates rather than safe deletions
- classify only empty or stale, non-referenced temp residue as `safe_to_delete`
- add focused unit coverage and sync the CLI inventory for the new command surface

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=repo-local residue audits MUST classify repo-named sibling
  directories and temp residue conservatively so registered worktrees stay protected, unregistered
  git checkouts stay review-only, and only low-risk temp leftovers surface as `safe_to_delete`;
  facet:lifecycle=validation,maintenance; facet:surface=cli; facet:consumer=agent,human;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- [`scripts/maintenance/audit_worktree_residue.py`](../../../../scripts/maintenance/audit_worktree_residue.py)
- [`tests/unit/scripts/test_audit_worktree_residue.py`](../../../../tests/unit/scripts/test_audit_worktree_residue.py)
- [`openspec/specs/control-plane-coordination/spec.md`](../../../../openspec/specs/control-plane-coordination/spec.md)
- [`docs/guides/reference/runbook-registry.md`](../../../../docs/guides/reference/runbook-registry.md)

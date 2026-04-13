# Proposal: Audit forbidden remote branches

______________________________________________________________________

## Why

The branch-role contract already blocks new publication of local-only `task/*` and
`integration/*` roles, and the tracked GitLab governance contract documents the same rule for
hosted collaboration. One operational gap remains after publication has already happened: the
repository has no canonical read-only surface that tells operators which locally tracked remote
refs still violate that contract and which delete command should clean them up.

That gap is active in the current repository state. Local remote-tracking refs already include
`origin/task/youtrack-runtime-convergence-handoff-20260401-150437`, which is a published
`task/*` branch role that should have remained local-only. Without a dedicated audit, forbidden
remote residue stays easy to miss and branch-governance cleanup becomes ad hoc.

______________________________________________________________________

## What Changes

In scope:

- add one read-only audit surface for local remote-tracking refs that flags published `task/*`
  and `integration/*` branches
- reuse canonical branch-promotion policy messages so push guards and residue audits explain the
  same violation in the same terms
- emit machine-readable JSON output, summary counts, and canonical
  `git push <remote> --delete <branch>` cleanup recommendations
- add focused unit coverage and script inventory documentation for the audit surface

Out of scope:

- fetching, pruning, or deleting remote refs automatically
- changing `submit/* -> dev -> master` promotion rules or pre-push guard behavior
- treating remote `submit/*` review branches as forbidden residue

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=provide a read-only audit surface for locally tracked
  remote refs that publish local-only `task/*` or `integration/*` branch roles so forbidden
  remote residue becomes visible and removable without redefining branch-promotion policy;
  facet:branch-governance=remote-audit

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/git/audit_forbidden_remote_branches.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/remote_audit.py`
  - `tests/unit/scripts/test_audit_forbidden_remote_branches.py`
  - `tests/unit/di_effect_tooling/branch_promotion/test_remote_audit.py`
  - `scripts/README.md`

- Interfaces, migrations, or operational risks:

  - low risk; the audit is read-only and scoped to local remote-tracking refs, so operators may
    need `git fetch --prune` separately when they want the freshest remote view

# Proposal: Clean Up OpenSpec Workspace Residue

______________________________________________________________________

## Why

The primary `dev` checkout can accumulate fileless directories under `openspec/changes/<slug>/`
after partial closeout or manual workspace cleanup. Git ignores those directories, but official
`openspec list` still renders them as active changes, which leaves the local-first integration
root looking dirty in practice while `git status` still appears clean.

The repository already has repo-local validation that flags incomplete active changes and
maintenance flows that normalize archive history, but it does not have a focused repo-root cleanup
surface for this residue pattern. Contributors currently need to diagnose the mismatch manually and
delete shell directories by hand.

______________________________________________________________________

## What Changes

In scope:

- add a repo-local maintenance command that detects and optionally removes fileless active-change
  shells from the current checkout
- document the official-vs-repo-local boundary for this residue pattern
- cover the cleanup flow with targeted unit tests and delta specs

Out of scope:

- changing official OpenSpec CLI lifecycle semantics or output
- mutating file-backed active changes or divergent task worktrees automatically
- repairing external MCP runtime cwd drift automatically

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: change=fileless active-change shells in the current checkout are workspace residue rather than canonical active lifecycle state; facet:lifecycle=implementation,archive; facet:surface=cli,docs; facet:authority=official,repo-local
- `openspec-validation`: change=repo-local tooling detects and cleans fileless active-change shells without touching file-backed active changes; facet:lifecycle=validation,archive; facet:surface=cli,docs; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/maintenance/cleanup_openspec_workspace_residue.py`
  - `tests/unit/scripts/test_cleanup_openspec_workspace_residue.py`
  - `openspec/changes/README.md`
  - `openspec/specs/change-lifecycle/spec.md`
  - `openspec/specs/openspec-validation/spec.md`

- Interfaces, migrations, or operational risks:

  - adds a local-only maintenance command with explicit `--apply`
  - cleanup deletes only fileless directories under `openspec/changes/`

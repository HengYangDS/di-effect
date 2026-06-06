# Proposal: Remote CI Import Style Fix

---

## Why

Remote GitLab changed-scope policy runs against the pushed ref delta, not just the last local task
worktree delta. Pipeline `2371` on `dev` showed that OpenSpec control-plane audit modules still used
absolute package submodule projection imports that local task-scoped gates did not cover.

## What Changes

- Replace control-plane audit residual submodule imports with full module namespace imports.
- Cover the remote changed-scope import-style expectation in proof-baseline.
- Keep the audit behavior and report output unchanged.

## Non-Goals

- No OpenSpec audit schema or payload changes.
- No command registry changes.
- No import-style checker redesign.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=remote-changed-scope-import-style; reuse=extend; change=remote
  changed-scope proof must enforce full module namespace imports for package submodules;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local

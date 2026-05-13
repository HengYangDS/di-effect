# Design: Harden OpenSpec Pending Lifecycle Scope

---

## Context

The OpenSpec workspace consistency owner reports two different facts:

- duplicate active/archive lifecycle slugs, derived from the repository tree
- pending lifecycle mutations, derived from local mutation state

The second fact was implemented through `git_changed_files(root, None, None)`. That helper is
intentionally broad: when policy or command-plane execution binds a governance-facts manifest, the
helper returns the bound changed-scope paths instead of inspecting the worktree. That behavior is
correct for changed-only gates, but incorrect for a diagnostic whose text claims the workspace is
post-archive and pre-commit.

---

## Decision

`read_openspec_workspace_consistency()` will keep using live filesystem discovery for active and
archived change directories, but pending lifecycle paths will call `git_changed_files()` with
`allow_bound_scope=False`.

This preserves the local advisory for real dirty state:

- unstaged lifecycle edits
- staged lifecycle edits
- untracked lifecycle files

It removes the false advisory for clean CI/pre-push checkouts where archive paths only appear
because the current commit diff is being validated.

---

## Alternatives Considered

- Suppress the warning in hosted CI by environment. Rejected because it would hide the distinction
  at the wrong layer and leave pre-push bound-scope runs noisy.
- Keep the warning but change wording. Rejected because the warning would still claim a dirty
  workspace when the underlying state is a committed diff.
- Treat all archive paths in changed scope as normal. Rejected because local post-archive,
  pre-commit workspaces still need a clear advisory before closeout.

---

## Validation

Focused unit coverage asserts the pending lifecycle query disables bound changed-scope resolution.
The broader proof path is policy/open-spec validation plus emulator and remote CI warning scanning
after closeout.

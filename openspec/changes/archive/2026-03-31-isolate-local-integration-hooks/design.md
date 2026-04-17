# Design: Isolate local integration plumbing from git hooks

## Decision

Use process-local git configuration for integration plumbing instead of mutating repository config or
disabling hooks globally.

---

## Rationale

- The local-first contract in `control-plane-coordination` requires deterministic replay through a
  dedicated integration worktree.
- Repository hooks are still valuable for ordinary authoring and push flows, so global disablement
  would weaken the wrong surface.
- Linked worktrees expose `.git` as an indirection file, so the helper must resolve the concrete git
  directory before creating a private empty hooks directory.

---

## Mechanism

- Read `.git` directly:

  - use the directory when the checkout is primary
  - parse `gitdir:` indirection when the checkout is linked

- Create one empty `no-hooks` directory inside the resolved git directory.
- Prefix only replay and fast-forward git commands with `-c core.hooksPath=<empty-dir>`.

---

## Non-Goals

- disabling `pre-push` hooks for explicit collaboration steps
- changing the `task/* -> dev -> master` promotion topology
- introducing hosted MR/PR dependence into the local integration path

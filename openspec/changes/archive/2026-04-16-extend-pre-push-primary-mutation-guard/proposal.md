# Proposal: Extend Pre-push Primary Mutation Guard

## Why

`pre-push` still enforced only the primary-branch invariant while `pre-commit` and
`prepare-commit-msg` already blocked tracked mutations in the primary checkout. That gap let
operators carry a dirty `dev` worktree further into the push boundary before the mutation guard
could stop them.

---

## What Changes

- extend `.githooks/pre-push` to run the shared primary mutation guard after the branch guard
- keep guard ordering deterministic so branch failures still short-circuit before mutation checks
- add targeted regression coverage for the new `pre-push` mutation-guard path

---

## Impact

- closes the last local hook gap for primary-worktree dirty protection
- keeps the shared guard runner contract aligned across commit and push entrypoints
- makes accidental `dev` mutations fail earlier in the local workflow

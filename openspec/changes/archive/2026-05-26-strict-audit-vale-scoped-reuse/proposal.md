# Proposal: Strict Audit Vale Scoped Reuse

---

## Summary

Reduce pre-push full-policy latency by letting the strict Vale audit reuse a previous clean full
audit and recheck only changed Vale-scope Markdown when runtime and configuration proof remain
equivalent.

## Why

The previous closeout produced a concrete timing residual:

- pre-push total: `207.76s` against a `180.00s` budget;
- policy full: `204.25s` against a `150.00s` budget;
- strict audits: `71.58s`, with strict Vale taking `66.81s`.

Hot strict-audit cache works, but any Markdown change inside the Vale scope makes the Vale mode fall
back to a full repository prose scan. That is stronger than necessary when a previous full Vale
audit is cached, tool/runtime inputs are unchanged, and the working tree is clean.

## Reuse Decision

`extend`: reuse the existing strict-audit cache, repo-state runtime fingerprints, Vale strict
configuration, and policy full lane. Do not raise timing budgets, remove Vale, add another prose
linter, or create a parallel quality registry.

## What Changes

- Add a scoped strict-audit reuse path for Vale.
- When a cached clean Vale audit exists, the runtime fingerprint still matches, and the worktree is
  clean, compute changed Markdown files between the cached head and current head inside the
  configured Vale scope.
- Run strict Vale only on those changed files.
- On success, advance the normal strict Vale cache entry for the current head so subsequent
  full-policy runs can use the existing hot cache path.

## Out Of Scope

- Changing Vale rules, baselines, or style semantics.
- Changing timing budgets.
- Adding a new quality gate or new dependency.
- Applying scoped reuse to Ruff, markdownlint, or mdformat before similar timing evidence justifies
  it.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=strict-audit-cache; reuse=extend; change=Vale strict audits MAY reuse a
  cached clean full audit by rechecking only changed Vale-scope Markdown when runtime/config inputs
  remain equivalent and the worktree is clean; facet:surface=cli

## Validation

- Focused strict-audit unit tests.
- `di-effect repo check quality strict-audits --cache`.
- Changed-scope policy gates.
- OpenSpec validate/archive checks.
- Remote GitLab `dev` and `master` CI after closeout.

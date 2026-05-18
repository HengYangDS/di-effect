# Scale Design-Prep Resolution Ledger

## Summary

Extend the retained design-prep resolution ledger so maintainers can record audited decisions for
exact paths and path prefixes. This keeps the design-prep quarry useful without forcing hundreds of
duplicated per-file TOML rows for retired surfaces such as historical `scripts/` entrypoints or
branch-local archived OpenSpec material.

## Why

The retained `task/kernel-convergence-design-prep` worktree still contains hundreds of terminal
queue entries. Some entries are valuable future design material, but other entries belong to whole
stale surfaces that current `dev` has already replaced with canonical command-plane modules,
OpenSpec lifecycle rules, and package-owned checks. The existing ledger could only close exact
paths, which made high-confidence batch decisions slow, noisy, and token-heavy for agents.

## What Changes

- control-plane-coordination subject=design-prep-terminal-accounting reuse=extend change=Allow
  tracked design-prep resolutions to select either one exact path or one relative path prefix, while
  preserving exact-path precedence and explicit evidence fields.

## Impact

- Maintainers can close clearly obsolete design-prep families with one auditable decision.
- Exact path decisions remain supported and take precedence over prefix decisions.
- The retained design-prep worktree remains read-only; no quarry files or branch state are mutated.

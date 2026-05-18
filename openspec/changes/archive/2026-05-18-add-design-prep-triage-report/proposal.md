# Add Design-Prep Triage Report

## Summary

Add a read-only `design-prep-triage` report that groups retained design-prep terminal entries by
semantic follow-up category and recommended next action.

## Why

The remaining design-prep queue is no longer mostly low-risk generated residue. It now contains
configuration policy, rules, skills, OpenSpec truth, decision records, architecture docs, package
code, and tests. Agents need a compact, repeatable view of those categories before opening more
absorption or rejection slices.

## What Changes

- control-plane-coordination subject=design-prep-terminal-accounting reuse=extend change=Expose
  retained design-prep terminal entries through semantic triage buckets without mutating the quarry.

## Impact

- Agents can pick the next slice from a compact machine-readable report instead of rereading the
  full terminal account.
- The report remains advisory; it does not claim absorption, reject material, or change
  design-prep worktree state.

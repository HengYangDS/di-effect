# Resolve Design-Prep Generated Artifacts

## Summary

Reject retained design-prep generated documentation and report artifacts as absorption candidates.
These files remain evidence in the quarry, but current `dev` must rebuild generated views from live
metadata, package sources, and decision records.

## Why

The design-prep queue still contains generated DocOS views, API reference output, ADR audit reports,
and generated metadata reports. Absorbing those files directly would make stale projections compete
with their owner truth. The previous scoped-resolution work now provides a compact way to close
those families with explicit evidence.

## What Changes

- control-plane-coordination subject=design-prep-terminal-accounting reuse=extend change=Record
  generated artifact families as rejected design-prep absorption material while preserving the
  retained worktree as read-only evidence.

## Impact

- Reduces design-prep terminal queue noise for generated artifacts.
- Keeps source-of-truth flows centered on current metadata, package sources, and decision records.
- Leaves substantive docs, rules, skills, packages, and tests queued for future scoped review.

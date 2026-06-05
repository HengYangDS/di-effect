# Design: Pre-push Proof Baseline Format Fix

---

## Context

The full pre-push Markdown format gate scans the complete tracked Markdown surface and reported one
live OpenSpec proof-baseline file. The repository formatter changed only wrapping for an existing
scenario line.

## Decision

Use `di-effect docs format markdown` on the reported file and archive this as a formatter repair
with `--skip-specs`, because the live `document-lifecycle` formatter requirement already owns this
behavior.

## Alternatives Rejected

- Raw `mdformat`: rejected because the repository wrapper is the formatter authority.
- Manual wrapping: rejected because it bypasses the failing gate.
- Adding a new live requirement: rejected because the existing document-lifecycle formatter
  requirement already covers policy-reported live OpenSpec format drift.

# Design: Strict Markdown Format Sweep

---

## Context

The strict quality audit runs repository Markdown format checks over a broad changed-scope surface
before protected branch publication. It reported formatter drift in examples docs and archived
OpenSpec files accumulated across the local integration batch.

## Decision

Use `di-effect docs format markdown` on the reported files and keep the patch mechanical. Archive
with `--skip-specs` because the live document-lifecycle contract already owns the formatter repair
path.

## Alternatives Rejected

- Raw `mdformat`: rejected because the repository wrapper is the policy authority.
- Hand-editing wrapping and list spacing: rejected because it can diverge from the gate.
- Changing strict audit scope: rejected because the audit correctly caught stale Markdown
  formatting.

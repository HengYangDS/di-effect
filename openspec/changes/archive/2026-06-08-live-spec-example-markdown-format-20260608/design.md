# Design: Live Spec And Example Markdown Format

---

## Context

The broad fast-cached Markdown format gate is the authority for live OpenSpec spec and examples
index formatting. The reported files only need repository formatter output from
`di-effect docs format markdown`.

## Decision

Keep the formatter output exactly as produced and archive with `--skip-specs`. The active deltas
exist to account for the touched live spec capabilities in live-spec-diff and agent-harness trigger
applicability; they do not introduce new semantic requirements.

## Alternatives Rejected

- Manual blank-line edits: rejected because the policy explicitly names the repository formatter as
  the repair path.
- Adding new live scenarios for this formatting-only repair: rejected because the live capability
  semantics do not change.

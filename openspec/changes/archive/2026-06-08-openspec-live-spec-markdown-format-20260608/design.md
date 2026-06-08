# Design: OpenSpec Live Spec Markdown Format

---

## Context

The full pre-push Markdown format gate is the authority for live OpenSpec spec formatting. The
reported files only need blank-line normalization from `di-effect docs format markdown`.

## Decision

Keep the formatter output exactly as produced and archive with `--skip-specs`. The active deltas
exist to account for the touched capabilities in live-spec-diff; they do not introduce new semantic
requirements.

## Alternatives Rejected

- Manual blank-line edits: rejected because the full policy explicitly names the repository
  formatter as the repair path.
- Removing formatter-required blank lines to satisfy `git diff --check`: rejected because it
  reintroduces the full-policy failure.
- Adding new live scenarios for this formatting-only repair: rejected because the live capability
  semantics do not change.

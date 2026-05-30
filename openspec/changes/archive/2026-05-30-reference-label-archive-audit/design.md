# Design: reference-label-archive-audit

## Decision

Extend the existing reference-label checker instead of adding a second archive linter. The checker
already owns generic label policy, role suggestions, reference-key validation, cache integration,
and docs command wiring. `--include-archive` should therefore be a scope switch on the same command.

The default stays `False` to preserve the documented historical-record boundary. The option is
included in the Markdown check fingerprint so a successful live-only cache entry cannot mask an
explicit archive audit.

## Archive Cleanup Boundary

This change repairs docs/dec and docs/planning archive records that are still part of the project
documentation surface. It does not rewrite OpenSpec historical archives, because those records are
change-lifecycle evidence and often preserve generated or historical proposal text.

## Alternatives Rejected

- Making archives blocking by default would convert historical evidence into broad standing debt.
- Adding an archive-only command would duplicate policy loading, parsing, and cache semantics.
- Rewriting all historical OpenSpec archive proposals would be high churn without improving live
  behavior.

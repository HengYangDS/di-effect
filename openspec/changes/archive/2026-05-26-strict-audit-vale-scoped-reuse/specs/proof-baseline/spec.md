## MODIFIED Requirements

### Requirement: Strict Audit Cache State Follows Configured Audit Scope

Strict-audit repo-state cache invalidation MUST use the configured strict-audit command scope for
the selected audit modes instead of broad repository-wide file globs.

#### Scenario: scoped Vale reuse checks only changed prose files after a clean full audit

- GIVEN a clean `strict-audits:vale` cache entry exists for an earlier head
- AND the current strict-audit runtime fingerprint matches that cached entry
- AND the current worktree is clean
- AND Git reports changed Markdown files inside the configured Vale scope between the cached head
  and the current head
- WHEN `di-effect repo check quality strict-audits --cache --mode vale` runs
- THEN it MAY run Vale only on those changed Markdown files
- AND it MUST update the normal Vale cache entry only after that scoped Vale run succeeds
- AND it MUST fall back to the full Vale audit when the runtime fingerprint changes, the worktree is
  dirty, or no scoped changed Markdown files can be proven

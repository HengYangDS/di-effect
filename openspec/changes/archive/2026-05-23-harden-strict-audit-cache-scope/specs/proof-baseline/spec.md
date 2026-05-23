# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Strict Audit Cache State Follows Configured Audit Scope

Strict-audit repo-state cache invalidation MUST use the configured strict-audit command scope for
the selected audit modes instead of broad repository-wide file globs.

#### Scenario: unscoped skill Markdown does not invalidate Markdown strict audits

- GIVEN a strict-audit cache entry exists for a Markdown strict-audit mode
- AND `skills/<skill>/SKILL.md` is outside the configured strict-audit Markdown and Vale scopes
- WHEN the repo-state cache validity for that mode is computed
- THEN the skill Markdown path MUST NOT be part of the invalidation scope
- AND the strict-audit cache MAY remain valid when no configured strict-audit input changed

#### Scenario: configured docs Markdown remains an invalidator

- GIVEN a strict-audit cache entry exists for a Markdown strict-audit mode
- AND `docs/**.md` is inside the configured strict-audit Markdown or Vale scope
- WHEN a docs Markdown path changes
- THEN the repo-state cache validity for the affected mode MUST include that path
- AND the strict-audit cache MUST be invalidated unless a more specific cache proof matches

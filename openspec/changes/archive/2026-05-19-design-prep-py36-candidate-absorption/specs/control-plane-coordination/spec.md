# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Retained Design-Prep Resolution Queues Stay Machine-Closable

Retained design-prep terminal queues MUST close current-LTS candidates through tracked resolution
rules with explicit evidence, without mutating the retained worktree or restoring retired executable
surfaces.

#### Scenario: py36 candidate rules require scoped filters

- GIVEN a design-prep terminal entry is classified as a py36-compatible candidate
- WHEN a tracked resolution rule closes that entry through a path prefix
- THEN the rule MUST include classification, top-level, and OpenSpec-requirement filters
- AND the rule MUST include an explicit reason, evidence refs, resolver id, and date

#### Scenario: stale retained topology closes without copying code

- GIVEN retained design-prep py36 candidates point at retired agents, scripts, DocOS, flat repo
  helpers, or pre-convergence work-tracking layouts
- WHEN current `dev` already owns the behavior through canonical package-owned modules and specs
- THEN terminal accounting MUST close those retained paths as absorbed or rejected with evidence
- AND it MUST NOT copy those retained files into current LTS code

#### Scenario: deferred post-LTS material keeps design-prep retained

- GIVEN terminal accounting still contains deferred post-LTS entries after current-LTS candidate
  closure
- WHEN the execution capsule summarizes design-prep readiness
- THEN `ready_for_deletion` MUST remain false
- AND the retained design-prep worktree MUST remain protected for future planning

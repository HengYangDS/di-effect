# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Changed-Scope Policy Lanes Share The Cached Fast Profile

Fast and local changed-scope policy lanes MUST invoke policy through one repository-owned cached
fast profile that preserves changed-scope semantics. Hosted policy jobs MUST use the selected cached
policy profile as the single authority for Python/public-private governance checks and MUST NOT run
a duplicate CI-local shell-maintained governance gate after that profile completes.

#### Scenario: hosted fast policy uses the shared cached fast profile

- GIVEN GitHub and GitLab CI templates are synchronized
- WHEN hosted policy jobs render a fast policy invocation
- THEN the command MUST include `--mode fast --profile fast-cached`
- AND generated workflow files MUST match the tracked templates

#### Scenario: hosted policy uses profile authority for governance gates

- GIVEN GitHub and GitLab CI templates are synchronized
- WHEN hosted policy jobs render their policy commands
- THEN Python layout, public API, private-symbol, public/private alias, execution-surface, and
  exception-budget governance MUST be selected by the policy profile
- AND the rendered hosted policy job MUST NOT append a second CI-local shell block that invokes
  those governance checks after `di-effect policy run` completes

# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Changed-Scope Policy Lanes Share The Cached Fast Profile

Fast and local changed-scope policy lanes MUST invoke policy through one repository-owned cached
fast profile that preserves changed-scope semantics.

#### Scenario: hosted fast policy uses the shared cached fast profile

- GIVEN GitHub and GitLab CI templates are synchronized
- WHEN hosted policy jobs render a fast policy invocation
- THEN the command MUST include `--mode fast --profile fast-cached`
- AND generated workflow files MUST match the tracked templates

#### Scenario: local fast CI uses the shared cached fast profile

- GIVEN `di-effect ci pipeline --mode fast` builds its policy stage
- WHEN it materializes the policy command
- THEN the command MUST include `--mode local --profile fast-cached --changed-only`
- AND the stage MUST still run a changed-scope policy lane rather than a full policy substitute

#### Scenario: changed-scope pre-push policy uses the shared cached fast profile

- GIVEN `.githooks/pre-push` plans its changed-scope policy gate
- WHEN it builds the policy command with the governance-facts manifest
- THEN the command MUST include `--mode local --profile fast-cached --changed-only`
- AND the command MUST remain part of the protected publication preflight before remote mutation

#### Scenario: cached fast profile inherits shared policy cache environment

- GIVEN the `fast-cached` policy profile is resolved
- WHEN profile defaults and process environment overrides are materialized
- THEN the profile MUST inherit `policy-cache-enabled`
- AND docs, mypy, CLI, and Mermaid policy defaults MUST remain changed-scope compatible

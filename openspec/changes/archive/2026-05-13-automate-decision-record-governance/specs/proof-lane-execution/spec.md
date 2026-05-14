## ADDED Requirements

### Requirement: Single-Writer Remediation Diagnostics

Single-writer checks MUST remain read-only and MUST provide remediation guidance that distinguishes
safe session migration from stale-session cleanup.

#### Scenario: single-writer diagnostics classify sessions

- GIVEN multiple local agent app-server processes are visible for one checkout
- WHEN single-writer validation runs
- THEN the report MUST distinguish the current process ancestry from other active sessions
- AND processes whose cwd no longer exists MUST be classified as stale
- AND the check MUST NOT terminate any process

#### Scenario: remediation guidance avoids unsafe process termination

- GIVEN other active sessions share the checkout root
- WHEN the single-writer check fails
- THEN the hint MUST direct operators to close or move the sessions into separate linked task
  worktrees
- AND stale-session cleanup MUST be described as an explicit operator action outside the check

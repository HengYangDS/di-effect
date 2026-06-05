## MODIFIED Requirements

### Requirement: Single-Writer Remediation Diagnostics

Single-writer checks MUST remain read-only, MUST use active writer leases as the blocking authority
for checkout mutation, MUST expose the canonical writer-conflict runtime surface without retired
session-conflict compatibility aliases, and MUST provide remediation guidance that distinguishes
safe session migration from stale-session cleanup.

#### Scenario: single-writer diagnostics classify sessions

- GIVEN multiple local agent app-server processes are visible for one checkout
- WHEN single-writer validation runs
- THEN the report MUST distinguish the current process ancestry from other active sessions
- AND processes whose cwd no longer exists MUST be classified as stale
- AND the check MUST NOT terminate any process
- AND process presence alone MUST NOT be treated as a writer conflict

#### Scenario: remediation guidance avoids unsafe process termination

- GIVEN other active sessions share the checkout root
- WHEN the single-writer check reports diagnostics
- THEN the hint MUST direct operators to close or move sessions into separate linked task worktrees
  before checkout mutation
- AND stale-session cleanup MUST be described as an explicit operator action outside the check

#### Scenario: active writer leases are the blocking authority

- GIVEN more than one non-stale control-plane task lease is bound to the same checkout root
- WHEN single-writer validation runs
- THEN the check MUST fail with the conflicting task ids, agents, and checkout root
- AND the check MUST NOT delete lease files or terminate any process

#### Scenario: stale leases do not block read-only validation

- GIVEN one or more expired control-plane task leases are bound to the checkout root
- WHEN single-writer validation runs
- THEN stale leases MUST be reported as non-blocking diagnostics
- AND takeover or cleanup MUST remain an explicit operator command outside validation

#### Scenario: legacy session-conflict compatibility alias is absent

- GIVEN active control-plane runtime source exposes shared-checkout conflict helpers
- WHEN callers need mutation blocking diagnostics for one checkout
- THEN they MUST call the canonical writer-conflict helper directly
- AND active runtime source MUST NOT preserve a session-conflict compatibility alias that forwards
  to the writer-conflict helper

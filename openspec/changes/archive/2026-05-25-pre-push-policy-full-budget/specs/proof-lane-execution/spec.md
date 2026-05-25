# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Pre-Push Timing Budgets Distinguish Jitter From Regression

Strict pre-push timing enforcement MUST continue to fail material timing regressions, but MUST NOT
turn a successful proof run into a failed publication solely because elapsed time exceeds a timing
budget by bounded local scheduler jitter. Triggered full-policy publication work MUST use a
dedicated timing stage and budget row so retained telemetry can distinguish protected full-policy
latency from ordinary serial routing latency.

#### Scenario: full policy publication uses a dedicated timing budget

- GIVEN `.githooks/pre-push` plans the triggered full policy publication gate
- WHEN hook timing telemetry is finalized for that run
- THEN the full policy step elapsed time MUST be accumulated under `policy_full`
- AND budget checks MUST include a dedicated `policy_full` row
- AND ordinary serial routing work MUST remain under `serial_steps`

#### Scenario: strict pre-push tolerates bounded timing jitter

- GIVEN strict pre-push has completed all runnable proof gates successfully
- AND one timing stage exceeds its configured budget by less than the governed jitter tolerance
- WHEN hook timing finalization evaluates budget enforcement
- THEN the hook MUST NOT fail solely for that bounded timing overrun
- AND the timing payload MUST continue to preserve measured stage durations for performance analysis

#### Scenario: strict pre-push still fails material timing overruns

- GIVEN strict pre-push has completed all runnable proof gates successfully
- AND one timing stage exceeds its configured budget by more than the governed jitter tolerance
- WHEN hook timing finalization evaluates budget enforcement
- THEN the hook MUST fail due to timing budget enforcement
- AND the failure output MUST identify the exceeded stage and configured budget

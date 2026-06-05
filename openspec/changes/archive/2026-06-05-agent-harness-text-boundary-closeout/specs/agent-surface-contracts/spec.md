# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor scans authority text through canonical line readers

- GIVEN the harness map selects agent-entrypoint or active-directive text paths for external
  vocabulary drift checks
- WHEN `di-effect repo check governance agent-harness` reads those paths
- THEN it MUST read line-oriented authority text through the canonical repository text IO boundary
- AND it MUST report line numbers without deriving lines through an ad hoc whole-text split boundary

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, or hide open residue.

#### Scenario: status report uses canonical structured report emission

- GIVEN the agent harness status command renders a human-facing report
- WHEN `di-effect repo check governance agent-harness-status` runs without JSON output
- THEN it MUST emit through the canonical structured report lifecycle
- AND it MUST preserve the invalid-report non-zero exit contract when validation issues exist

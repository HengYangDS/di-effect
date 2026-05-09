# Delta: Runtime Readiness

## ADDED Requirements

### Requirement: Canonical Local Runtime Services Stay Docker-Owned

Repo-owned canonical local runtime services MUST remain Docker-first, including PostgreSQL when it
belongs to the governed local stack.

#### Scenario: governed local runtime stack keeps database ownership inside Docker

- GIVEN a canonical local runtime stack includes PostgreSQL as part of its governed services
- WHEN maintainers publish or validate that stack
- THEN the PostgreSQL service MUST be expressed as a Docker-managed service
- AND persistent state MUST be owned through the governed runtime layout rather than host-native ad
  hoc setup

#### Scenario: host-native scratch services do not redefine readiness policy

- GIVEN an operator runs a personal host-native database outside the governed runtime stack
- WHEN runtime-readiness policy evaluates canonical repository readiness
- THEN that host-native service MAY remain a personal compatibility convenience
- BUT it MUST NOT redefine the canonical repository runtime contract

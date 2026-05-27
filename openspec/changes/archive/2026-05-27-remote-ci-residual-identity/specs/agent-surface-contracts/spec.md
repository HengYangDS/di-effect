# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Subject-Owned Skill Portfolio Contract

Tracked repository skills MUST be governed by one machine-readable subject-owned activation contract
that declares each active skill's subject, operation, authority, lifecycle, composition edges, and
compatibility aliases for retired skill names.

#### Scenario: remote CI runtime residual evidence routes to parity owner

- GIVEN retained remote CI evidence records a hosted job failure with a dependency-fetch,
  package-install, network-timeout, OpenSpec MCP smoke timeout, or runner-resource-pressure category
- WHEN skill opportunity evidence mining reads the structured remote CI JSONL evidence
- THEN it MUST route the unresolved residual to `di-effect-ci-runtime-parity-diagnosis`
- AND it MUST preserve provider, pipeline id, job id/name, ref, SHA, dependency source, failure
  pattern, smoke phase or timeout posture, retry posture, and recovery action when those fields are
  present
- AND a later clean parseable remote CI observation MUST close that live opportunity only when it
  matches the residual by provider plus job, pipeline, run, workflow run, or SHA/ref identity
- AND an unrelated later clean remote CI observation MUST NOT close the live opportunity

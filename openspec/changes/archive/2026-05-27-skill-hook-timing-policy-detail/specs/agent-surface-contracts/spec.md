# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
posture, activation-contract-derived relation proof coverage, and existing-skill residuals from
approved structured evidence while preserving tracked skill structure, activation coverage, and
proof ledgers as the SSOT, separating structural drift from coverage-gap candidates, and excluding
generated policy governance-fact artifacts from evidence inputs.

#### Scenario: hook timing overrun preserves matching policy timing context

- GIVEN the latest parseable hook timing row has a top-level budget overrun for full policy
- AND retained bounded policy timing rows include a matching full-policy timing observation
- WHEN `di-effect repo opportunity skill-scan` builds source detail for the hook timing residual
- THEN the emitted meta-skill evidence row MUST preserve the hook budget violation
- AND it SHOULD append compact policy timing context including wall time, cache mix, executed count,
  and the slowest executed policy steps
- AND stale or unmatched policy timing rows MUST NOT be attached as if they explained the hook
  timing residual

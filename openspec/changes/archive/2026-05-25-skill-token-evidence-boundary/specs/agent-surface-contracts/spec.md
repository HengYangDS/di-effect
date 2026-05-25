# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
coverage task projection, activation-contract health, activation-contract-derived coverage matrix
posture, and activation-contract-derived relation proof coverage while preserving tracked skill
activation contracts as the coverage and relation authority, excluding runtime artifact paths from
coverage-gap candidates, and excluding generated policy governance-fact artifacts from evidence
mining inputs.

#### Scenario: generic shell variables are not skill candidates

- GIVEN retained evidence contains lowercase shell or template variables such as `$path`,
  `$provider`, or `$branch`
- AND the evidence does not include an explicit missing-skill marker for those names
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST NOT emit `unmapped_skill_invocation` rows for those generic `$token` values
- AND unknown `$token` invocations MUST count as new-skill evidence only when they use the
  `$di-effect-*` or `$openspec-*` skill namespaces

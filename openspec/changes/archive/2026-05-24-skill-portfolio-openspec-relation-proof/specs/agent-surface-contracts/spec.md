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
activation contracts as the coverage and relation authority and excluding runtime artifact paths
from coverage-gap candidates.

#### Scenario: skill portfolio OpenSpec lifecycle relations stay primary-owned

- GIVEN `di-effect-skill-portfolio-governance` declares coactivation with
  `di-effect-openspec-governance` and shared `openspec-change-*` action skills
- WHEN `.config/tooling/repo/skill_proofs.yaml` proves a skill portfolio change that uses OpenSpec
  explore, propose, apply, or archive lifecycle helpers
- THEN the composition case MUST be owned by the `di-effect-skill-portfolio-governance` suite
- AND `expected_primary_skill` MUST remain `di-effect-skill-portfolio-governance`
- AND OpenSpec governance or `openspec-change-*` skills MUST appear only as supporting skills for
  that skill portfolio proof

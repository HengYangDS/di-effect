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

#### Scenario: relation coverage includes proof priority

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` declares `may_coactivate`,
  `supports`, or `excludes` relations
- WHEN `di-effect repo opportunity skill-proof` builds its JSON report
- THEN each `relation_coverage` row MUST include proof priority
- AND `supports` and `excludes` relations MUST be classified with required priority
- AND `may_coactivate` relations MUST be classified as optional unless activation-contract fields
  derive a high-risk recommendation

#### Scenario: high-risk coactivation recommendations stay warning-only

- GIVEN a declared `may_coactivate` relation has no matching composition proof case
- AND both endpoints share coordination or guard broadcast, high validation blast radius, and
  governance path scope in activation contracts
- WHEN `di-effect repo opportunity skill-proof` builds its report
- THEN the report MUST emit a warning finding with check `proof_relation_recommended`
- AND `di-effect repo opportunity skill-proof --fail-on-findings` MUST continue to fail only when
  failing findings remain
- AND `di-effect repo opportunity skill-proof-sync` MUST project the warning into a local task row
  that preserves relation priority and recommendation reasons

#### Scenario: OpenSpec action support relations are covered by parent composition proofs

- GIVEN the shared `openspec-change-explore`, `openspec-change-propose`, `openspec-change-apply`,
  and `openspec-change-archive` skills declare `supports = ["di-effect-openspec-governance"]`
- WHEN `di-effect repo opportunity skill-proof` builds relation coverage
- THEN each support relation MUST be covered by a composition case owned by
  `di-effect-openspec-governance`
- AND required relation gaps MUST be zero for those shared OpenSpec action skills

#### Scenario: routing near-miss and decay evidence remain bounded meta signals

- GIVEN retained evidence mentions wrong-skill triggers, activation misses, routing corrections,
  stale skills, reference drift, command drift, or skill decay
- WHEN `di-effect repo opportunity skill-scan` mines evidence
- THEN routing near-miss signals MUST map to the `evaluate` meta-skill family
- AND skill decay or drift signals MUST map to the `lifecycle` meta-skill family
- AND the scanner MUST NOT create open-ended meta-skill families for those phrasing variants

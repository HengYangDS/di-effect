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

#### Scenario: skill proof reports relation coverage

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` declares `may_coactivate`,
  `supports`, or `excludes` relations
- WHEN `di-effect repo opportunity skill-proof` builds its JSON report
- THEN the report MUST include `relation_coverage` rows derived from activation-contract relations
- AND the summary MUST include declared, covered, uncovered, required, and required-uncovered
  relation counts
- AND relation coverage MUST NOT replace activation-contract relation validation

#### Scenario: required relation gaps are actionable without blocking warning-only proof reports

- GIVEN a declared `supports` or `excludes` relation has no matching composition or conflict proof
  case
- WHEN `di-effect repo opportunity skill-proof` builds its report
- THEN the report MUST emit a warning finding with check `proof_relation_uncovered`
- AND `di-effect repo opportunity skill-proof --fail-on-findings` MUST continue to fail only when
  failing findings remain
- AND `di-effect repo opportunity skill-proof-sync` MUST project the warning into a local task row
  that preserves the source skill, relation kind, target skill, and source finding id

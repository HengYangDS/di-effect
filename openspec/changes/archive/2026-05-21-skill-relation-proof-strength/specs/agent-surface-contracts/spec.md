# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Proof Covers Composition And Conflict Cases

Tracked skill proofs MUST support explicit composition and conflict-resolution cases in the single
proof ledger so the portfolio can prove multi-skill routing behavior without replacing the required
lifecycle case kinds or creating relationship side registries.

#### Scenario: relation proof cases stay primary-owned

- GIVEN `.config/tooling/repo/skill_proofs.yaml` includes a `composition_activation` or
  `conflict_resolution` case
- WHEN skill-scan or skill-proof validates the proof suite
- THEN the case SHOULD live in the suite named by `expected_primary_skill`
- AND a mismatch SHOULD emit a deterministic warning or opportunity without changing activation
  contract relation authority

#### Scenario: relation proof acceptance names the boundary

- GIVEN `.config/tooling/repo/skill_proofs.yaml` includes a `composition_activation` or
  `conflict_resolution` case with acceptance statements
- WHEN skill-scan or skill-proof validates the proof suite
- THEN composition acceptance SHOULD identify the primary owner and supporting/helper boundary
- AND conflict acceptance SHOULD identify the primary owner and conflict, forbidden, or exclusion
  boundary

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
coverage task projection, activation-contract health, activation-contract-derived coverage matrix
posture, and activation-contract-derived relation proof coverage while preserving tracked skill
activation contracts as the coverage and relation authority and excluding runtime artifact paths
from coverage-gap candidates.

#### Scenario: recommended coactivation gaps can close through primary-owned composition cases

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` derives high-risk recommended
  `may_coactivate` relation proof gaps
- WHEN `.config/tooling/repo/skill_proofs.yaml` adds composition cases owned by the expected primary
  skill suites
- THEN `di-effect repo opportunity skill-proof` MUST count those relation rows as covered
- AND recommended relation gaps SHOULD be zero when every high-risk pair has such a case

#### Scenario: proof-strength opportunities are structural

- GIVEN a relation proof case has a primary-suite mismatch or weak relation-boundary acceptance
- WHEN `di-effect repo opportunity skill-scan` builds structural opportunities
- THEN it MUST emit deterministic proof-case opportunity rows
- AND those rows MUST remain structural skill portfolio opportunities rather than evidence-backed
  new-skill candidates

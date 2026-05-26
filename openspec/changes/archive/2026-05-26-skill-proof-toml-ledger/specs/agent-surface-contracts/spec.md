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

#### Scenario: skill proof ledger uses repository policy format

- GIVEN `.config/tooling/repo/skill_proofs.toml` is the single skill-proof ledger
- WHEN `di-effect repo opportunity skill-scan` or `di-effect repo opportunity skill-proof` loads
  proof suites
- THEN the loader MUST use the canonical TOML helper
- AND the proof runner MUST preserve the same suite, case, relation, coverage, and report semantics
  previously attached to the centralized proof ledger
- AND proof validation MUST NOT replace activation contracts, skill interfaces, or proof report
  semantics

#### Scenario: retired skill proof YAML is rejected

- GIVEN `.config/tooling/repo/skill_proofs.yaml` exists in tracked or changed scope
- WHEN `di-effect repo check quality format-selection` evaluates that scope
- THEN the format-selection gate MUST fail with guidance to use
  `.config/tooling/repo/skill_proofs.toml`

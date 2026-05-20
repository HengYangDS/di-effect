# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, and governed skill
evaluation contract drift while preserving tracked skill activation contracts as the coverage
authority.

#### Scenario: present skill eval contracts are validated

- GIVEN a tracked skill publishes `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST validate the eval root, version, declared skill identity, and cases
- AND invalid eval contracts MUST emit deterministic opportunity rows
- AND eval validation MUST NOT replace `skills/<skill>/agents/interface.yaml` or activation coverage
  contracts

#### Scenario: meta-skill guidance requires behavior proof

- GIVEN active `SKILL.md` guidance discusses meta skills, skill evaluation, trigger accuracy,
  negative controls, or forward tests
- WHEN the skill does not publish `skills/<skill>/eval.yaml`
- THEN `di-effect repo opportunity skill-scan` MUST emit a `missing_eval_contract` row
- AND the row MUST stay in the structural skill portfolio category rather than evidence-backed
  new-skill or contract-gap categories

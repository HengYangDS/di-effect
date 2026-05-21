# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill
evaluation contract drift, deterministic skill-evaluation report status, and portfolio eval coverage
posture while preserving tracked skill activation contracts as the coverage authority.

#### Scenario: skill eval runner classifies portfolio coverage

- GIVEN tracked skills exist with or without `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-eval` builds its report
- THEN it MUST emit a coverage row for each tracked skill
- AND each row MUST classify the skill as covered, required, recommended, or optional
- AND coverage classification MUST derive high-impact recommendations from tracked activation
  contracts instead of a parallel routing registry

#### Scenario: recommended coverage stays warning-only

- GIVEN a skill lacks `eval.yaml`
- AND its activation contract shows high-impact governed scope
- WHEN `di-effect repo opportunity skill-eval --fail-on-findings` runs
- THEN the missing coverage SHOULD be reported as a warning finding
- AND the command MUST NOT exit non-zero unless failing findings remain

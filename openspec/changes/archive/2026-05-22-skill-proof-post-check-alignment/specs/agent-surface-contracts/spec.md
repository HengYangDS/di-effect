# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Neutral Skill Interface Contract

Tracked repository skills MUST publish one backend-neutral canonical machine interface that any
supported backend can consume.

#### Scenario: post-check commands are covered by closure proof

- GIVEN a retained skill declares registered `di-effect` command families in activation contract
  `post_checks`
- WHEN the skill has a proof suite with `closure_validation` cases
- THEN every registered activation post-check command family MUST appear in closure validation
  `validation_commands`
- AND missing command coverage MUST be reported by the skill opportunity and proof gates before
  closeout

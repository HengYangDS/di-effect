# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

The skill-opportunity scanner MUST mine bounded retained execution evidence into existing-skill,
meta-skill, or candidate-skill opportunities without treating generated reports, broad runtime
artifacts, or chat-only memory as authority.

#### Scenario: remote CI scheduler residual routes to existing skill owner

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the last parseable remote CI observation in file order reports a scheduler residual, manual
  retry requirement, retry requirement, or stuck remote `created` state
- AND stuck remote `created` state MAY be proven by explicit age seconds or by provider `created_at`
  plus an `observed_at`, `checked_at`, or `detected_at` timestamp at least 300 seconds after
  creation
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted opportunity row MUST name `di-effect-ci-runtime-parity-diagnosis` as the owning
  skill
- AND the row MUST preserve provider, pipeline or run id, ref, status, retry posture, recovery
  action, and explicit or derived age as source detail when present
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail in the projected task
  row

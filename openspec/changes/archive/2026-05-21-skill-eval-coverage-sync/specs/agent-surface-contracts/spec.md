# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill
evaluation contract drift, deterministic skill-evaluation report status, portfolio eval coverage
posture, and eval coverage task projection while preserving tracked skill activation contracts as
the coverage authority.

#### Scenario: eval coverage findings become local task rows

- GIVEN `di-effect repo opportunity skill-eval` has emitted coverage findings in
  `var/artifacts/skills/eval_report.json`
- WHEN `di-effect repo opportunity skill-eval-sync --apply` runs
- THEN it MUST write `var/artifacts/skills/eval_tasks.json`
- AND each task MUST preserve the source finding id, skill, coverage status, severity, evidence, and
  coverage reasons
- AND it MUST project only `eval_coverage_required` and `eval_coverage_recommended` findings

#### Scenario: eval coverage sync preserves source authority boundaries

- GIVEN structural skill opportunities are stored in `var/artifacts/skills/opportunities.json`
- AND eval coverage posture is stored in `var/artifacts/skills/eval_report.json`
- WHEN task projection commands run
- THEN `di-effect repo opportunity skill-sync` MUST continue to project structural opportunity rows
- AND `di-effect repo opportunity skill-eval-sync` MUST continue to project eval coverage backlog
  rows
- AND neither command MUST duplicate coverage classification rules from activation contracts

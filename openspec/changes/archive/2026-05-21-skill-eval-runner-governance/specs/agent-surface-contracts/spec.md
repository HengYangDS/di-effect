# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill
evaluation contract drift, and deterministic skill-evaluation report status while preserving tracked
skill activation contracts as the coverage authority.

#### Scenario: skill eval runner emits deterministic artifacts

- GIVEN one or more tracked skills publish `skills/<skill>/eval.yaml`
- WHEN `di-effect repo opportunity skill-eval` builds its report
- THEN it MUST emit JSON and Markdown artifacts under the canonical skill artifact root
- AND the report MUST summarize contract count, case count, pass count, warning count, failure
  count, and findings
- AND closeout gate mode MUST exit non-zero when failing eval findings remain

#### Scenario: skill eval runner validates references without execution

- GIVEN an eval case declares expected skills, forbidden skills, expected pre-reads, or validation
  commands
- WHEN `di-effect repo opportunity skill-eval` evaluates the case
- THEN it MUST verify referenced skills and pre-read paths against tracked repository state
- AND it MUST resolve validation commands against the public command plane
- AND it MUST NOT execute prompt text or arbitrary validation commands

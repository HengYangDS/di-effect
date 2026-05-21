# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill
evaluation contract drift, deterministic skill-evaluation report status, portfolio eval coverage
posture, and eval coverage task projection while preserving tracked skill activation contracts as
the coverage authority and excluding runtime artifact paths from coverage-gap candidates.

#### Scenario: runtime evidence paths do not become coverage gaps

- GIVEN retained evidence text mentions repeated `var/**` runtime artifact paths
- WHEN `di-effect repo opportunity skill-scan` builds uncovered path evidence rows
- THEN it MUST NOT emit `uncovered_path_evidence` rows for those runtime paths
- AND it MUST still read approved retained evidence files as evidence sources

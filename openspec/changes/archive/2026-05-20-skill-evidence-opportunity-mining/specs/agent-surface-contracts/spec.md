# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent and repeated activation coverage gaps while preserving tracked skill activation contracts as
the coverage authority.

#### Scenario: unknown skill invocation becomes a candidate row

- GIVEN retained evidence mentions an unknown `$skill` token or an explicit `missing skill: <name>`
  marker
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include an `unmapped_skill_invocation` row with category `evidence_new_skill`
- AND the row MUST preserve evidence source paths and source count

#### Scenario: repeated uncovered path evidence becomes a coverage-gap row

- GIVEN two or more retained evidence sources mention the same repository path
- AND that path does not match any tracked skill activation contract row
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include an `uncovered_path_evidence` row with category
  `evidence_contract_gap`
- AND the row MUST preserve evidence source paths and source count

#### Scenario: activation contracts remain the coverage authority

- GIVEN retained evidence mentions a repository path
- AND `.config/tooling/repo/skill_activation_contracts.toml` maps that path to one or more skills
- WHEN evidence mining evaluates the path
- THEN the scanner MUST NOT emit an uncovered-path row for that path
- AND it MUST reuse the canonical activation matching logic instead of duplicating path-glob rules

#### Scenario: live skill opportunity output is not recursive input

- GIVEN `di-effect repo opportunity skill-scan` writes `var/artifacts/skills/opportunities.json` or
  `var/artifacts/skills/opportunities.md`
- WHEN an evidence scan mines inputs after those files are written
- THEN it MUST NOT use those live output files as evidence for new rows
- AND historical snapshots may be read only from the governed skill-opportunity history location

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
posture, and activation-contract-derived relation proof coverage while preserving tracked skill
structure, activation coverage, and proof ledgers as the SSOT, separating structural drift from
coverage-gap candidates, and excluding generated policy governance-fact artifacts from evidence
inputs.

#### Scenario: subject-first skill-gap markers become candidate rows

- GIVEN retained evidence uses a subject-first explicit skill-gap marker such as
  `skill gap: <name>`, `skill needed: <name>`, or `技能缺口：<name>`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST treat the marker as bounded explicit unknown-skill evidence
- AND the extracted name MUST flow through the same canonical skill-name normalization used by
  `missing skill: <name>` evidence
- AND generic discovery-gap prose without a named skill candidate MUST remain bounded meta-skill
  evidence rather than ordinary new-skill evidence

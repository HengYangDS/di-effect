# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
coverage task projection, activation-contract health, activation-contract-derived coverage matrix
posture, and activation-contract-derived relation proof coverage while preserving tracked skill
activation contracts as the coverage and relation authority, excluding runtime artifact paths from
coverage-gap candidates, and excluding generated policy governance-fact artifacts from evidence
mining inputs.

#### Scenario: skill discovery gap evidence stays evaluative

- GIVEN retained evidence says new skill discovery, skill opportunity discovery, or skill
  self-discovery has a gap
- AND the evidence does not name an explicit missing skill candidate
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include a `meta_skill_evidence` row with category `evidence_meta_skill`
- AND the row MUST classify the signal as the bounded `evaluate` meta-skill family
- AND the scanner MUST NOT infer an ordinary `evidence_new_skill` candidate from the generic
  discovery-gap phrasing

#### Scenario: generated policy evidence is not mined as skill evidence

- GIVEN `di-effect policy run` writes generated governance facts, manifests, or policy logs under
  `var/evidence/**`
- AND those generated artifacts contain skill-proof, skill-opportunity, or skill-discovery command
  text copied from activation obligations or changed files
- WHEN `di-effect repo opportunity skill-scan` mines retained evidence
- THEN the scanner MUST NOT use those generated policy artifacts as evidence sources
- AND it MUST NOT emit meta-skill or new-skill candidate rows from generated policy artifact text

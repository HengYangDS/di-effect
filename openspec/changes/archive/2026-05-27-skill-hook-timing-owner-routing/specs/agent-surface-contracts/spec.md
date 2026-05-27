# Delta for agent-surface-contracts

---

## RENAMED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

- FROM: hook timing budget overruns become evaluate evidence
- TO: hook timing budget overruns route to quality gate evidence
- Reason: Hook timing overruns are existing quality-gate feedback-loop residuals unless separate
  evidence names a skill-system issue.

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
posture, activation-contract-derived relation proof coverage, and existing-skill residuals from
approved structured evidence while preserving tracked skill structure, activation coverage, and
proof ledgers as the SSOT, separating structural drift from coverage-gap candidates, and excluding
generated policy governance-fact artifacts from evidence inputs.

#### Scenario: hook timing budget overruns route to quality gate owner

- GIVEN retained hook timing telemetry records approved pre-commit or pre-push JSONL events
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include an `evidence_existing_skill` row for `di-effect-quality-gate-triage`
  only when the latest parseable hook timing event in that file has top-level `budget_exceeded=true`
- AND the row MUST use an issue that identifies a hook timing residual
- AND the row MUST preserve source paths and compact source details when present
- AND earlier budget overruns followed by a subsequent in-budget hook timing event MUST NOT emit a
  current skill opportunity row

#### Scenario: hook timing source detail stays timing evidence

- GIVEN retained hook timing telemetry records JSONL rows under approved hook timing evidence files
- AND the latest parseable row has top-level `budget_exceeded=true`
- AND that row carries string `budget_violations`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted quality-gate opportunity row MUST preserve those budget violation strings as
  source detail for the hook timing evidence file
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail and
  `di-effect-quality-gate-triage` ownership in the projected task row
- AND matching policy timing context MAY be appended as compact diagnostic detail
- AND the scanner MUST NOT classify the hook timing residual as `meta_skill_evidence` unless
  separate evidence in the same source explicitly names a skill-system routing, proof, lifecycle,
  representation, safety, or meta-skill issue

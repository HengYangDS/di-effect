# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Decision Governance Reports Detect Post-Closeout Drift

ADR/DEC governance MUST expose read-only review reports that identify semantic aging, changed
implementation/spec targets, and high-authority record quality without mutating primary decision
records.

#### Scenario: staleness report identifies stale and dangling evidence

- GIVEN ADR and DEC primary records exist
- WHEN `di-effect docs decision staleness` runs
- THEN the report MUST count records whose `Record Review Date` exceeds the configured review window
- AND it MUST report decision edges that reference archived OpenSpec change paths
- AND it MUST report missing repository-local implementation, spec, evidence, or registry targets
- AND it MUST NOT mutate primary records or generated decision artifacts

#### Scenario: drift radar maps changed targets to governing decisions

- GIVEN changed repository paths can be resolved between a base ref and a head ref
- WHEN `di-effect docs decision drift` runs
- THEN changed implementation, OpenSpec, evidence, and command targets MUST map back to governing
  ADR/DEC graph edges
- AND the report MUST recommend record review or semantic version updates when changed paths touch
  governed targets
- AND the command MUST support an explicit fail-on-findings mode for blocking review workflows

#### Scenario: trace exposes grouped decision lenses

- GIVEN the derived ADR/DEC decision graph exists
- WHEN `di-effect docs decision trace` runs
- THEN command references MUST be first-class graph edges
- AND the trace command MUST support command and OpenSpec capability filters
- AND the trace command MUST summarize matches by package, command, OpenSpec capability, process
  surface, or record when requested

#### Scenario: authoring dry-run reports generated artifact preflight

- GIVEN an operator invokes `di-effect docs decision create --dry-run` or
  `di-effect docs decision update --dry-run`
- WHEN generated artifact refresh is enabled
- THEN the dry-run MUST plan affected generated decision artifacts without writing them
- AND it MUST include guidance for implementation-link impact text and concrete ledger evidence

#### Scenario: spot-check report covers high-authority decisions

- GIVEN high-authority ADR and DEC records govern current architecture and process boundaries
- WHEN `di-effect docs decision spot-check` runs without explicit record ids
- THEN the report MUST inspect ADR-038 through ADR-041 and DEC-009 through DEC-011
- AND it MUST report position, meaning, role, mechanism, and evidence columns for each sampled
  record

#### Scenario: authority overlap fails conservatively

- GIVEN an ADR or DEC primary record title, scope, or decision text appears to belong to the other
  decision family
- WHEN `di-effect docs check quality decision-boundary` runs
- THEN the gate MUST fail when other-family authority terms are present without own-family authority
  terms
- AND it MUST allow mixed wording when the owning ADR/DEC authority is explicit

#### Scenario: local closeout evidence bundle summarizes decision proof

- GIVEN ADR/DEC primary records and generated decision graph edges exist
- WHEN `di-effect docs decision evidence-bundle` runs
- THEN the command MUST write a repository-local bundle under `var/evidence/` by default
- AND the bundle MUST summarize policy command, decision gates, trace samples, generated artifact
  drift, artifact findings, and latest ledger events
- AND the bundle MUST remain local evidence rather than tracked decision authority

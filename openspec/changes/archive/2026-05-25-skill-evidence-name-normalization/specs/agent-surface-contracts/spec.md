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

#### Scenario: explicit skill shorthand resolves to canonical names

- GIVEN retained evidence uses an explicit missing-skill marker with a bare skill shorthand
- AND the tracked portfolio already contains a namespaced skill matching that shorthand
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST resolve the evidence to the existing canonical skill name before deciding
  whether it is unknown
- AND it MUST NOT emit a new-skill candidate for an existing canonical skill

#### Scenario: bare repo skill candidates use the repository namespace

- GIVEN retained evidence uses an explicit missing-skill marker with a bare unknown skill name
- AND the active tracked portfolio uses namespaced repository skills without bare active skill names
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit the candidate under the repository `di-effect-*` namespace
- AND namespaced `$di-effect-*` or `$openspec-*` evidence MUST remain unchanged

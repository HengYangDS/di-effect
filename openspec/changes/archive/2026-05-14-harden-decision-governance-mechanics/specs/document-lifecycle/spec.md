# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Decision Governance Machine Schemas Are Enforced

Decision artifact validation MUST validate the tracked decision-family registry and the generated
decision-record manifest against their tracked machine schema contracts, and the generated manifest
MUST project the registry-owned family mechanics needed for ADR and DEC parity.

#### Scenario: registry and manifest schema violations block artifact success

- GIVEN the repository contains ADR/DEC decision-family and manifest schema files
- WHEN decision artifact validation plans generated artifacts
- THEN the family registry MUST be validated against the decision-family registry schema
- AND the generated decision-record manifest MUST be validated against the decision-record manifest
  schema
- AND the manifest family payloads MUST include registry-owned template, authority, index,
  dependency-map, required-field, forbidden-field, and cross-family reference-role fields
- AND schema violations MUST be reported as decision artifact findings before the artifact check can
  pass

### Requirement: Decision Review Report Schemas Are Enforced

Decision review reports that write optional JSON evidence MUST validate staleness, drift, and
spot-check report payloads against their tracked report schemas before writing.

#### Scenario: malformed review report payloads fail before persistence

- GIVEN a decision review command is invoked with `--report-json`
- AND the report type has a tracked report schema
- WHEN the report payload violates that schema
- THEN the command MUST fail before writing the JSON report
- AND the failure MUST identify the report type schema violation

### Requirement: Decision Review Evidence Is Persisted

Docs policy execution that runs decision review reports MUST write machine-readable staleness,
drift, and spot-check evidence under the governed reports tree.

#### Scenario: docs policy records review report JSON

- GIVEN docs-focused policy execution includes decision staleness, drift radar, and spot-check steps
- WHEN those steps run
- THEN the staleness step MUST pass
  `--report-json var/reports/governance/decision-staleness-report.json`
- AND the drift step MUST pass `--report-json var/reports/governance/decision-drift-radar.json`
- AND the spot-check step MUST pass
  `--report-json var/reports/governance/decision-spot-check-report.json`
- AND the resulting report paths MUST stay under the repository-governed `var/reports` tree

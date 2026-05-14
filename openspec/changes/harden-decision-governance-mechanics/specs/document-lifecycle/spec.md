# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Decision Governance Machine Schemas Are Enforced

Decision artifact validation MUST validate the tracked decision-family registry and the generated
decision-record manifest against their tracked machine schema contracts.

#### Scenario: registry and manifest schema violations block artifact success

- GIVEN the repository contains ADR/DEC decision-family and manifest schema files
- WHEN decision artifact validation plans generated artifacts
- THEN the family registry MUST be validated against the decision-family registry schema
- AND the generated decision-record manifest MUST be validated against the decision-record manifest
  schema
- AND schema violations MUST be reported as decision artifact findings before the artifact check can
  pass

### Requirement: Decision Drift Radar Evidence Is Persisted

Docs policy execution that runs the decision drift radar MUST write a machine-readable drift report
under the governed reports tree.

#### Scenario: docs policy records drift radar JSON

- GIVEN docs-focused policy execution includes the decision drift radar step
- WHEN the step runs against the configured base and head refs
- THEN it MUST pass `--report-json var/reports/governance/decision-drift-radar.json`
- AND the resulting report path MUST stay under the repository-governed `var/reports` tree

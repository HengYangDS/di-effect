# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Batch Closeout Regenerates Control Artifacts

DocOS batch closeout MUST regenerate and validate tracked control-plane artifacts after local
task-branch replay so machine projections remain consistent with the current documentation graph.

#### Scenario: final closeout syncs derived metadata

- GIVEN a DocOS batch has replayed one or more local task branches onto `dev`
- WHEN final integration acceptance runs
- THEN maintainers MUST run the existing DocOS artifact owner to regenerate tracked control
  artifacts
- AND they MUST validate those artifacts with the corresponding check command
- AND they MUST NOT hand-edit generated artifact payloads as source-of-truth content

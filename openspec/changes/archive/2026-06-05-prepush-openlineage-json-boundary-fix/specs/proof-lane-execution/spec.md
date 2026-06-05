## MODIFIED Requirements

### Requirement: Branch Publication Proof Repairs Governed Drift

Strict branch-publication proof failures MUST be repaired through canonical source and helper
surfaces rather than bypassed.

#### Scenario: strict push OpenLineage test JSON repair uses test helpers

- GIVEN a strict branch-publication proof reports direct JSON parsing in an OpenLineage test
- WHEN the captured event payload is decoded for assertions
- THEN the test MUST parse the JSON mapping through `tests._json.parse_json_mapping_text`
- AND the text-boundary proof MUST pass before task closeout

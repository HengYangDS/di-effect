# ir-governance Delta

## MODIFIED Requirements

### Requirement: Selected Framework Role Membranes

Selected framework integrations MUST sit behind explicit role membranes.

#### Scenario: terminal overclaim scanning uses canonical text IO

- GIVEN terminal architecture contract helpers scan active documentation for framework overclaims
- WHEN the scanner reads candidate documentation paths
- THEN it MUST use canonical repository text IO helpers
- AND it MUST NOT open-code `Path.read_text(...).splitlines()`

# Delta for repo-ontology-governance

---

## ADDED Requirements

### Requirement: Generated Documentation Projections Have Typed Derived Identity

Generated documentation projection files MUST be classified as derived documentation assets with a
distinct storage boundary, while their source records remain the canonical owners of the facts they
project.

#### Scenario: generated docs use generated projection classification

- GIVEN DocOS registry or taxonomy classifies a tracked path under `docs/_generated/`
- WHEN repo ontology or docs catalog generation evaluates that path
- THEN the path MUST resolve to a generated documentation projection classification
- AND `source_of_truth` MUST remain false
- AND `authority` MUST remain derived
- AND the row MUST preserve enough owner or provenance metadata for humans and agents to find the
  canonical source

#### Scenario: derived projection conflicts with owner source

- GIVEN a generated documentation projection conflicts with a source decision record, registry row,
  OpenSpec spec, or repo ontology input
- WHEN maintainers evaluate the conflict
- THEN the owner source MUST remain authoritative
- AND the projection MUST be regenerated or corrected through the generator path

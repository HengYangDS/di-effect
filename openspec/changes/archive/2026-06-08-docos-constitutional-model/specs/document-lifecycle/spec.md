# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Constitutional Model Uses Existing Authority Surfaces

DocOS MUST define its knowledge-sedimentation model, audience model, entity budget, and
SSOT/MECE/DRY tests through existing canonical documentation authority rather than a parallel
charter surface.

#### Scenario: operating model states first principles

- GIVEN a maintainer needs to understand what DocOS means
- WHEN they read the reusable documentation operating model
- THEN the model MUST define DocOS as knowledge sedimentation rather than directory cleanup
- AND it MUST define the audience model, sedimentation loop, entity budget, and SSOT/MECE/DRY tests

#### Scenario: repository adoption binds the model locally

- GIVEN the repository applies the reusable DocOS model
- WHEN maintainers read the repository documentation adoption contract
- THEN the contract MUST identify the canonical DocOS authority set
- AND it MUST forbid new DocOS entities unless existing metadata, relation, generated-view, or
  OpenSpec state cannot express the distinction without ambiguity

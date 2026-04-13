# Architecture Modeling Specification

______________________________________________________________________

## Purpose

Architecture model ownership and modeling-tool truth surfaces.

______________________________________________________________________

## Requirements

### Requirement: Architecture Modeling

The system SHALL treat the repo-wide ontology control plane as the canonical architecture source and SHALL use LikeC4 with Mermaid export as a derived rendering surface rather than as the sole architecture truth.

#### Scenario: Derived architecture render is generated from canonical ontology

- GIVEN canonical repo-ontology inputs under
  [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta/) and capability-local truth
  surfaces
- WHEN maintainers render architecture views
- THEN the renderer MUST consume those canonical inputs or a compiled view derived from them
- AND the produced LikeC4 or Mermaid artifacts MUST remain derived outputs

#### Scenario: Rendered model drift does not override ontology truth

- GIVEN a LikeC4 model or exported Mermaid file drifts from the canonical repo ontology
- WHEN validation compares the sources
- THEN the ontology control plane MUST remain authoritative
- AND maintainers MUST regenerate or correct the rendered model instead of promoting the drifted file to truth

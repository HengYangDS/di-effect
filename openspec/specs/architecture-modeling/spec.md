# Architecture Modeling Specification

---

## Purpose

Architecture model ownership and modeling-tool truth surfaces.

---

## Requirements

### Requirement: Architecture Modeling

The system SHALL use LikeC4 as the single architecture modeling tool
with Mermaid export for documentation.

#### Scenario: Model validation

- GIVEN a `.c4` model file under `tools/likec4/models/`
- WHEN the LikeC4 CLI validates the model
- THEN no errors are reported

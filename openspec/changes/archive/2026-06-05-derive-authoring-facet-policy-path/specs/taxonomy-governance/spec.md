# Delta for taxonomy-governance

---

## MODIFIED Requirements

### Requirement: Active Proposal Facet Coverage Uses Registry Policy

The repository OpenSpec taxonomy MUST treat active proposal facet coverage as a projection of the
tracked dynamic facet coverage policy rather than as a separate SDD routing registry.

#### Scenario: authoring surfaces project the coverage policy

- GIVEN an authoring surface or capability taxonomy routing README explains proposal capability
  bullet metadata
- WHEN it describes required dynamic facet coverage
- THEN it MUST project the tracked dynamic facet coverage policy
- AND it MUST NOT define a second proposal-specific facet registry
- AND regression coverage MUST verify the surface from the tracked policy rather than from
  hard-coded duplicate axis constants
- AND regression coverage MUST use the tracked policy path constant rather than a separate
  filename-only check

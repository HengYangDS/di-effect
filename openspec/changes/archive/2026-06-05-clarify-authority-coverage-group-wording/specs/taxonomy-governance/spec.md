# Delta for taxonomy-governance

---

## MODIFIED Requirements

### Requirement: Active Proposal Facet Coverage Uses Registry Policy

The repository OpenSpec taxonomy MUST treat active proposal facet coverage as a projection of the
tracked dynamic facet coverage policy rather than as a separate SDD routing registry.

#### Scenario: schema and configuration surfaces stay projections

- GIVEN OpenSpec schema instructions or project configuration describe proposal facet coverage
- WHEN maintainers update active proposal facet coverage rules
- THEN those instructions MUST project the tracked dynamic facet coverage policy
- AND they MUST NOT define independent coverage axes or authority groups
- AND they MUST preserve the tracked authority coverage group as an at-least-one choice set rather
  than a single exact-one axis

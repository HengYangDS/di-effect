# catalog-lineage Delta

## ADDED Requirements

### Requirement: OpenMetadata carries attributes and not rules

The OpenMetadata table request MUST carry attributes (owners, tags, tier and domain) and MUST
refuse policy rule metadata such as `rules`, `policy`, `conditions` or `obligations`.

#### Scenario: Attributes cross and rules are refused

- GIVEN a catalog entry with owners, tags, tier and domain, and entries carrying rule metadata
- WHEN the table request is built
- THEN attributes MUST cross and a rule key MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata_projection.py::test_attributes_cross_to_openmetadata_but_rules_do_not

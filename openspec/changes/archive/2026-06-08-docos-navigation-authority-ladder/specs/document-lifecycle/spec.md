# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Navigation Views Route To Owner Authority

DocOS navigation views MUST route readers through owner authority surfaces before evidence or
generated views when the reader needs current truth.

#### Scenario: portal exposes authority ladder

- GIVEN a reader enters through the documentation portal
- WHEN more than one document appears relevant
- THEN the portal MUST distinguish source judgment, change authority, use authority, evidence, and
  derived views
- AND it MUST state that derived views route to owners rather than own facts

#### Scenario: zones separate storage from authority

- GIVEN a reader enters through the zone map
- WHEN they inspect a physical documentation zone
- THEN the zone page MUST explain that zones are storage and governance boundaries
- AND it MUST tell readers how each zone promotes, repairs, or routes authority

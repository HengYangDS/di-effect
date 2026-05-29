## MODIFIED Requirements

### Requirement: Dependency Floors Match The Terminal Python Epoch

Repository dependency proof lanes MUST keep tests for current direct dependency floors derived from
the owner metadata rather than hard-coded upgraded values.

#### Scenario: dependency floor tests derive current owner floors

- GIVEN a package owner metadata file declares the active floor for a direct dependency
- WHEN a proof test validates generated requirement projections for that dependency
- THEN the positive expected floor MUST be read from the owner metadata
- AND hard-coded literals MUST be reserved for retired negative-control floors

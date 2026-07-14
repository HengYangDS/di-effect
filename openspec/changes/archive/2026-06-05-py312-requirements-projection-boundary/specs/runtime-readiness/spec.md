# runtime-readiness Delta

## MODIFIED Requirements

### Requirement: Dependency And Tooling Versions Track Supported Latest Stable

Runtime readiness surfaces MUST keep Python 3.12+ dependency declarations, development tooling, CI
bootstrap tools, and Docker Compose runtime image tags aligned with the latest stable versions that
are compatible with repository policy and upstream resolver or registry constraints.

#### Scenario: generated requirements state projection authority

- GIVEN generated development, optional, and package-local requirements files are refreshed
- WHEN those files are written
- THEN their headers MUST state that pyproject metadata is the source of truth
- AND their headers MUST identify the file as an install or compatibility projection rather than a
  dependency authority

#### Scenario: optional profile roles describe resolver lanes

- GIVEN optional profile groups are declared for broad ecosystem compatibility checks
- WHEN runtime readiness or requirement documentation describes those profiles
- THEN each profile role MUST describe the resolver-lane boundary
- AND profile role text MUST NOT imply framework admission into the semantic architecture

#### Scenario: managed MCP venv follows the Python 3.12 floor

- GIVEN the MCP runtime is asked to create or use a managed venv
- WHEN the selected interpreter reports a version below Python 3.12
- THEN managed venv resolution MUST fail closed with a Python 3.12 floor message
- AND callers MAY still choose a compliant interpreter explicitly

#### Scenario: active dependency guidance removes runtime floor residue

- GIVEN active ADRs, runbooks, and helper tests describe optional tooling dependencies
- WHEN they reference Python runtime compatibility
- THEN they MUST describe the repository Python 3.12+ floor and portability lanes
- AND they MUST NOT preserve Python 3.7, 3.8, 3.10, or 3.11 language as active compatibility policy

#### Scenario: governance helper models use canonical attrs declarations

- GIVEN runtime-readiness policy helpers are touched while maintaining dependency projection
  boundaries
- WHEN they need immutable value objects
- THEN they MUST use the repository-standard `attrs.frozen` declaration style
- AND they MUST NOT introduce a parallel dataclass style for the same policy-helper layer

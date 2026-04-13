# Delta for change-lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: Extract Topology Moves Require Design Evidence

Active changes that declare `reuse=extract` MUST include `design.md` before repo-local
completeness validation passes.

#### Scenario: extract transition without design fails completeness

- GIVEN an active change proposal declares `reuse=extract` for a capability bullet
- WHEN repo-local completeness validation evaluates the change folder
- THEN `design.md` MUST exist in that change folder
- AND completeness validation MUST fail when `design.md` is missing

# Delta for openspec-validation

______________________________________________________________________

## ADDED Requirements

### Requirement: Proposal Capability Contract Diagnostics Stay Consistent

Repo-local OpenSpec validation and routing consumers MUST interpret active proposal
capability sections through the same contract rules so direct-capability diagnostics stay
consistent without changing live capability ownership semantics.

#### Scenario: Missing section or malformed capability bullet is reported consistently

- GIVEN an active `proposal.md` omits a required capability section or contains a malformed
  capability bullet
- WHEN repo-local OpenSpec validation reads the proposal contract
- THEN the proposal MUST fail validation
- AND the failure output MUST identify the missing section or malformed bullet using the
  shared proposal contract rules

#### Scenario: Metadata and facet diagnostics survive shared proposal parsing

- GIVEN an active proposal bullet is parsed successfully but lacks required metadata or uses
  invalid dynamic facet values
- WHEN repo-local OpenSpec validation evaluates the parsed contract
- THEN the change MUST fail validation
- AND the failure output MUST preserve both metadata and dynamic-facet diagnostics for that
  capability

#### Scenario: Dynamic facet policy load failure does not erase parsed capability coverage

- GIVEN repo-local OpenSpec validation can parse proposal capability bullets but the tracked
  dynamic facet policy is invalid
- WHEN the shared proposal contract is read
- THEN the parsed capability entries MUST remain available to downstream validation consumers
- AND the contract MUST surface the facet-policy failure explicitly instead of silently
  dropping proposal coverage

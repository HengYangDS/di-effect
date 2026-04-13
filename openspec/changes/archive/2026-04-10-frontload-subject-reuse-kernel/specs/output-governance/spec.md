# Delta for output-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Governance Reflection Projects Active Routing Kernel Signals

Governance reflection reports MUST project active change subject, reuse, and routing-governance
findings from the same routed proposal surface instead of inventing a separate reporting dialect.

#### Scenario: reflection report includes active subject and reuse projections

- GIVEN active change routing entries exist in the current workspace
- WHEN the governance reflection report is generated
- THEN the report MUST include active change subject and reuse sections derived from those entries
- AND the machine-readable payload MUST carry the same projections

#### Scenario: reflection report carries active governance findings without a second report plane

- GIVEN active routing governance findings exist for the current workspace
- WHEN the governance reflection report is generated
- THEN the report MUST include those findings in both human and machine output
- AND the repository MUST NOT require a separate standalone meta-governance report for the same
  signals

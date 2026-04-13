# Delta: Taxonomy Governance

## ADDED Requirements

### Requirement: Canonical Subject Owners Stay Singular Across Code And Docs

The repository MUST keep one canonical owner surface per subject across package and documentation
topology, and repeated helpers or repeated explanation surfaces MUST converge or retire before new
owners are introduced.

#### Scenario: constitutional subject converges on one source text

- GIVEN repository constitutional meaning is being updated
- WHEN maintainers decide where that meaning lives
- THEN one canonical source text MUST own the constitutional subject
- AND parallel constitutional files MUST be merged or retired instead of remaining co-equal

#### Scenario: repeated helper or prose surfaces force convergence before a new owner appears

- GIVEN maintainers detect repeated helper implementations or repeated explanation docs for the same
  subject
- WHEN they prepare the next convergence slice
- THEN they MUST choose reuse, extraction, or retirement before adding another owner surface
- AND the repository MUST NOT accept a new parallel owner just because the old topology is
  inconvenient

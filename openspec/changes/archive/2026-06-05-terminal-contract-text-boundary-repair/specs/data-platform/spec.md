# data-platform Delta

## MODIFIED Requirements

### Requirement: Data Platform Keeps Frameworks Behind Owned Contracts

The data platform MUST keep external framework integrations behind repo-owned contracts, registries,
and optional dependency boundaries until a concrete adapter contract promotes a framework into
production semantics. Terminal contract scanners that read active documentation to police
target-design support claims MUST use canonical repository text IO helpers instead of direct file
reads.

#### Scenario: terminal overclaim scanner uses canonical text line reads

- GIVEN the terminal framework overclaim scanner evaluates active repository documentation
- WHEN it reads documentation lines to report target-design overclaims with line numbers
- THEN it MUST read those lines through the canonical stdlib text IO helper
- AND it MUST NOT read the file directly through `Path.read_text(...).splitlines()`

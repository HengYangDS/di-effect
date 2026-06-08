## ADDED Requirements

### Requirement: Broad Ty Findings Are Resolved At Dynamic Boundaries

Broad `ty` proof-lane findings in proof-owned command and runtime helpers MUST be resolved at the
local dynamic boundary with explicit typed adapters or runner contracts.

#### Scenario: dynamic payload access stays typed

- GIVEN a proof-owned runtime helper consumes ledger, registry, or report payloads loaded from
  dynamic data
- WHEN the broad `ty` lane flags keyed access through an ambiguous dynamic mapping
- THEN the helper MUST normalize the payload into a typed local record shape before keyed access
- AND it MUST preserve the existing validation semantics

#### Scenario: command helper runners follow the helper contract

- GIVEN a command helper accepts a runner contract over `object`
- WHEN a proof-owned command registers a local runner with that helper
- THEN the local runner MUST accept the helper contract and normalize any required runtime fields
  locally
- AND it MUST NOT narrow the callable parameter type in a way that fails the broad `ty` lane

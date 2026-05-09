# kernel Specification Delta

## MODIFIED Requirements

### Requirement: Governance Package Core

The core runtime MUST enforce mandatory IR emission and audit envelope wrapping for all
subject-transition events.

#### Scenario: Mandatory Audit Wrap

- Given a core runtime transition
- When the execution begins
- Then the transition MUST emit a signed Audit Envelope containing the transition's IR CAS hash.

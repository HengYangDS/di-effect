# repository-checks Delta

## ADDED Requirements

### Requirement: The proof runs the service tests

The full proof MUST run the repository's service tests against the Compose stacks they start by
running the `services` Nox session over its default paths, and MUST fail when the session
fails.

#### Scenario: the proof declares and runs the service tests

- GIVEN the repository profile that declares the proof's gates
- WHEN the full proof runs
- THEN it MUST run the `services-acceptance` gate, whose command is the `services` Nox session
  with the online network policy and the 1800-second timeout, and the gate MUST be one of the
  proof's gates
- Acceptance:
  tests/unit/repository/test_proof_gates.py::test_the_proof_runs_the_service_tests

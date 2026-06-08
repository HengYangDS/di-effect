# Delta: Runtime Readiness Scenario Topology Titles

---

## MODIFIED Requirements

### Requirement: Canonical Host Env Readiness Requires Import-Ready Locked Requirements

Runtime readiness specs MUST keep scenario headings unique within the live capability so topology
diagnostics can identify coverage anchors without ambiguity.

#### Scenario: hosted non-portability jobs inherit the authority Python image

- FROM Scenario: hosted non-portability jobs stay on the authority default Python
- TO Scenario: hosted non-portability jobs inherit the authority Python image
- GIVEN the live runtime-readiness spec contains a hosted non-portability job scenario under
  host-env readiness
- WHEN live spec topology validation runs
- THEN this scenario MUST use a title distinct from CI-runtime policy scenarios

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness specs MUST keep scenario headings unique within the live capability so topology
diagnostics can identify coverage anchors without ambiguity.

#### Scenario: CI runtime policy keeps hosted non-portability jobs on authority Python

- FROM Scenario: hosted non-portability jobs stay on the authority default Python
- TO Scenario: CI runtime policy keeps hosted non-portability jobs on authority Python
- GIVEN the live runtime-readiness spec contains a hosted non-portability job scenario under CI
  runtime policy
- WHEN live spec topology validation runs
- THEN this scenario MUST use a title distinct from host-env readiness scenarios

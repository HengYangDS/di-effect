# Delta: Kernel Scenario Topology Titles

---

## MODIFIED Requirements

### Requirement: Unified CLI Entry Point

The repository MUST keep live scenario headings traceable when validation introduces topology
diagnostics.

#### Scenario: env doctor uses the unified CLI entry point

- FROM Scenario:
- TO Scenario: env doctor uses the unified CLI entry point
- GIVEN the unified CLI entry point requirement documents environment readiness
- WHEN the live `kernel` spec is evaluated for scenario topology
- THEN the scenario heading MUST be nonblank and traceable

### Requirement: Universal Gate Hardening

The repository MUST keep live scenario headings traceable when validation introduces topology
diagnostics.

#### Scenario: architecture contract violations block commits

- FROM Scenario:
- TO Scenario: architecture contract violations block commits
- GIVEN the universal gate hardening requirement documents commit blocking behavior
- WHEN the live `kernel` spec is evaluated for scenario topology
- THEN the scenario heading MUST be nonblank and traceable

### Requirement: Public Env Plane Stays Thin

The repository MUST keep live scenario headings traceable when validation introduces topology
diagnostics.

#### Scenario: env bootstrap delegates to package owners

- FROM Scenario:
- TO Scenario: env bootstrap delegates to package owners
- GIVEN the public env plane requirement documents package-owned bootstrap delegation
- WHEN the live `kernel` spec is evaluated for scenario topology
- THEN the scenario heading MUST be nonblank and traceable

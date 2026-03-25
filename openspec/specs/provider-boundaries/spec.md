# Provider Boundaries Specification

---

## Purpose

Provider adapter boundary contracts across neutral ports.

---

## Requirements

### Requirement: Provider Boundary Isolation

Each work-tracking provider adapter MUST implement the `ControlPlanePort` interface without leaking provider-specific types across the boundary.

#### Scenario: Provider-specific type leak

- GIVEN a provider adapter returns a provider-specific object
- WHEN the boundary check inspects return types
- THEN a violation MUST be reported

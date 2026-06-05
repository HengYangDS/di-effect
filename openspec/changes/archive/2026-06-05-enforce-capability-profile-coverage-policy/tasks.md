# Tasks: enforce-capability-profile-coverage-policy

---

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm existing dynamic facet registry and capability profile validation owners.
- [x] 0.2 Confirm the coverage policy should extend the existing dynamic facet registry.
- [x] 0.3 Confirm live profile gaps before selecting mandatory axes.

---

## Implementation

- [x] 1.1 Add machine-readable coverage policy to the dynamic facet registry.
- [x] 1.2 Load and validate coverage policy axes through dynamic facet tooling.
- [x] 1.3 Enforce required coverage axes and authority axis groups in capability profile validation.
- [x] 1.4 Repair the live `agent-telemetry` profile authority coverage gap.

---

## Validation

- [x] 2.1 Add focused unit coverage for dynamic facet policy loading and validation.
- [x] 2.2 Add focused unit coverage for capability profile coverage failures.
- [x] 2.3 Run focused unit tests and OpenSpec profile checks.
- [x] 2.4 Run OpenSpec validation gates, lint, and formatting checks.
- [x] 2.5 Archive the change through the official OpenSpec lifecycle.

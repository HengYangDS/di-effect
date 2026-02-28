# Rationale

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

### Single Backend Only

- **Strengths**: Simpler code and fewer tests.
- **Constraints**: C-extension availability makes it unreliable across environments.

### Dual-path MapBackend - Selected

- **Strengths**: Performance where available, safe fallback where not.
- **Constraints**: Requires parity tests and explicit selection wiring.

---

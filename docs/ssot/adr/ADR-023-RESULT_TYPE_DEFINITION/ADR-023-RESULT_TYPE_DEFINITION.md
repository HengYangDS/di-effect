# ADR-023: Result Type Definition

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-02-28
- **Last Updated**: 2026-02-28
- **Latest Version**: 4.9
- **Scope**: Core (di-effect-core)
- **Constraints**: See [Constraints](04_CONSTRAINTS.md)
- **Reference map**: [ADR Index](../ADR_INDEX.md)

> **Boundary Statement**: This ADR governs the Result algebra, explicit error boundaries, and
> observability semantics; user code and plugins are out of scope.
>
> **Ops Note**: Logging uses `di_effect_core.serde.safe_encode` (ADR-026); if unavailable, fall back
> to safe string rendering.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](09_IMPACT_ASSESSMENT.md) (if applicable)
>
> **Usage**: Start from first-principles invariants; do not treat existing code as authority.

---

## Section Index

This document is split into focused sections:

- [Table of Contents](01_TABLE_OF_CONTENTS.md)
- [Background](02_BACKGROUND.md)
- [Problem Statement](03_PROBLEM_STATEMENT.md)
- [Constraints](04_CONSTRAINTS.md)
- [Decision](05_DECISION.md)
- [Rationale](06_RATIONALE.md)
- [Selection Guidance](07_SELECTION_GUIDANCE.md)
- [Architecture Boundary](08_ARCHITECTURE_BOUNDARY.md)
- [Impact Assessment](09_IMPACT_ASSESSMENT.md)
- [Alternatives](10_ALTERNATIVES.md)
- [References](11_REFERENCES.md)
- [Appendix](12_APPENDIX.md)
- [Version History](13_VERSION_HISTORY.md)

For cross-links and navigation, use the section index above.

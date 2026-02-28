# ADR-023: Result Type Definition

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-02-28
- **Last Updated**: 2026-02-28
- **Latest Version**: 4.9
- **Scope**: Core (di-effect-core)
- **Constraints**: See [Constraints](#constraints)
- **Reference map**:
  [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR governs the Result algebra, explicit error boundaries, and
> observability semantics; user code and plugins are out of scope.
>
> **Ops Note**: Logging uses `di_effect_core.serde.safe_encode` (ADR-026); if unavailable, fall back
> to safe string rendering.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Start from first-principles invariants; do not treat existing code as authority.

---

## Section Index

This document is split into focused sections:

- [Table of Contents](ADR-023-RESULT_TYPE_DEFINITION/01_TABLE_OF_CONTENTS.md)
- [Background](ADR-023-RESULT_TYPE_DEFINITION/02_BACKGROUND.md)
- [Problem Statement](ADR-023-RESULT_TYPE_DEFINITION/03_PROBLEM_STATEMENT.md)
- [Constraints](ADR-023-RESULT_TYPE_DEFINITION/04_CONSTRAINTS.md)
- [Decision](ADR-023-RESULT_TYPE_DEFINITION/05_DECISION.md)
- [Rationale](ADR-023-RESULT_TYPE_DEFINITION/06_RATIONALE.md)
- [Selection Guidance](ADR-023-RESULT_TYPE_DEFINITION/07_SELECTION_GUIDANCE.md)
- [Architecture Boundary](ADR-023-RESULT_TYPE_DEFINITION/08_ARCHITECTURE_BOUNDARY.md)
- [Impact Assessment](ADR-023-RESULT_TYPE_DEFINITION/09_IMPACT_ASSESSMENT.md)
- [Alternatives](ADR-023-RESULT_TYPE_DEFINITION/10_ALTERNATIVES.md)
- [References](ADR-023-RESULT_TYPE_DEFINITION/11_REFERENCES.md)
- [Appendix](ADR-023-RESULT_TYPE_DEFINITION/12_APPENDIX.md)
- [Version History](ADR-023-RESULT_TYPE_DEFINITION/13_VERSION_HISTORY.md)

---

For cross-links and navigation, use the section index above.

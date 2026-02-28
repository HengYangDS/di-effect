# ADR-001: Core Data Structure Immutability

- **Last Updated**: 2026-02-28

- **Decision Makers**: Architecture Committee | Tech Lead

- **Priority**: P0

- **Status**: Accepted

- **Decision Date**: 2026-01-23

- **Updated**: 2026-02-20

- **Latest Version**: 2.10

- **Scope**: di-effect-core / Core

- **Constraints**: See [Constraints](#constraints)

- **Reference map**:
  [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR constrains immutability to di-effect-core core data structures;
> business code, and plugins are out of scope; Scope is a runtime-store exception.
>
> **Ops Note**: See [Compatibility Strategy](#compatibility-strategy) (dual-path and soft
> dependency).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Keep core data structures immutable; only `Scope` provides a mutable runtime store
> exception.

---

## Section Index

This document is split into focused sections:

- [Table of Contents](ADR-001-IMMUTABILITY/01_TABLE_OF_CONTENTS.md)
- [Background](ADR-001-IMMUTABILITY/02_BACKGROUND.md)
- [Problem Statement](ADR-001-IMMUTABILITY/03_PROBLEM_STATEMENT.md)
- [Constraints](ADR-001-IMMUTABILITY/04_CONSTRAINTS.md)
- [Decision](ADR-001-IMMUTABILITY/05_DECISION.md)
- [Rationale](ADR-001-IMMUTABILITY/06_RATIONALE.md)
- [Selection Guidance](ADR-001-IMMUTABILITY/07_SELECTION_GUIDANCE.md)
- [Architecture Boundary](ADR-001-IMMUTABILITY/08_ARCHITECTURE_BOUNDARY.md)
- [Impact Assessment](ADR-001-IMMUTABILITY/09_IMPACT_ASSESSMENT.md)
- [Compatibility Strategy](ADR-001-IMMUTABILITY/10_COMPATIBILITY_STRATEGY.md)
- [Alternatives](ADR-001-IMMUTABILITY/11_ALTERNATIVES.md)
- [References](ADR-001-IMMUTABILITY/12_REFERENCES.md)
- [Appendix](ADR-001-IMMUTABILITY/13_APPENDIX.md)
- [Version History](ADR-001-IMMUTABILITY/14_VERSION_HISTORY.md)

---

For cross-links and navigation, use the section index above.

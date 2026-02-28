# ADR-001: Core Data Structure Immutability

- **Last Updated**: 2026-02-28

- **Decision Makers**: Architecture Committee | Tech Lead

- **Priority**: P0

- **Status**: Accepted

- **Decision Date**: 2026-01-23

- **Updated**: 2026-02-20

- **Latest Version**: 2.10

- **Scope**: di-effect-core / Core

- **Constraints**: See [Constraints](04_CONSTRAINTS.md)

- **Reference map**: [ADR Index](../ADR_INDEX.md)

> **Boundary Statement**: This ADR constrains immutability to di-effect-core core data structures;
> business code, and plugins are out of scope; Scope is a runtime-store exception.
>
> **Ops Note**: See [Compatibility Strategy](10_COMPATIBILITY_STRATEGY.md) (dual-path and soft
> dependency).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](09_IMPACT_ASSESSMENT.md) (if applicable)
>
> **Usage**: Keep core data structures immutable; only `Scope` provides a mutable runtime store
> exception.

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
- [Compatibility Strategy](10_COMPATIBILITY_STRATEGY.md)
- [Alternatives](11_ALTERNATIVES.md)
- [References](12_REFERENCES.md)
- [Appendix](13_APPENDIX.md)
- [Version History](14_VERSION_HISTORY.md)

For cross-links and navigation, use the section index above.

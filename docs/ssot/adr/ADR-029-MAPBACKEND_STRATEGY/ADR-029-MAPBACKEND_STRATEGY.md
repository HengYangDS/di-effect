# ADR-029: MapBackend Strategy and Diagnostics

- **Last Updated**: 2026-02-28

- **Decision Makers**: Architecture Committee | Tech Lead

- **Priority**: P0

- **Status**: Accepted

- **Decision Date**: 2026-01-26

- **Updated**: 2026-02-20

- **Latest Version**: 1.5

- **Scope**: di-effect-core / Core / map_backend

- **Constraints**: See [Constraints](04_CONSTRAINTS.md)

- **Reference map**: [ADR Index](../ADR_INDEX.md)

> **Boundary Statement**: This ADR defines MapBackend selection, semantics, and diagnostics; compat
> boundary is defined in ADR-032; immutability and version semantics are defined in ADR-001.
>
> **Ops Note**: Dependency ranges and extras are SSOT in `pyproject.toml`.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](09_IMPACT_ASSESSMENT.md) (if applicable)
>
> **Usage**: Use this ADR as the SSOT for MapBackend selection, semantics, and diagnostic payloads.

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

# ADR-029: MapBackend Strategy and Diagnostics

- **Last Updated**: 2026-02-28

- **Decision Makers**: Architecture Committee | Tech Lead

- **Priority**: P0

- **Status**: Accepted

- **Decision Date**: 2026-01-26

- **Updated**: 2026-02-20

- **Latest Version**: 1.5

- **Scope**: di-effect-core / Core / map_backend

- **Constraints**: See [Constraints](#constraints)

- **Reference map**:
  [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines MapBackend selection, semantics, and diagnostics; compat
> boundary is defined in ADR-032; immutability and version semantics are defined in ADR-001.
>
> **Ops Note**: Dependency ranges and extras are SSOT in `pyproject.toml`.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use this ADR as the SSOT for MapBackend selection, semantics, and diagnostic payloads.

---

## Section Index

This document is split into focused sections:

- [Table of Contents](ADR-029-MAPBACKEND_STRATEGY/01_TABLE_OF_CONTENTS.md)
- [Background](ADR-029-MAPBACKEND_STRATEGY/02_BACKGROUND.md)
- [Problem Statement](ADR-029-MAPBACKEND_STRATEGY/03_PROBLEM_STATEMENT.md)
- [Constraints](ADR-029-MAPBACKEND_STRATEGY/04_CONSTRAINTS.md)
- [Decision](ADR-029-MAPBACKEND_STRATEGY/05_DECISION.md)
- [Rationale](ADR-029-MAPBACKEND_STRATEGY/06_RATIONALE.md)
- [Selection Guidance](ADR-029-MAPBACKEND_STRATEGY/07_SELECTION_GUIDANCE.md)
- [Architecture Boundary](ADR-029-MAPBACKEND_STRATEGY/08_ARCHITECTURE_BOUNDARY.md)
- [Impact Assessment](ADR-029-MAPBACKEND_STRATEGY/09_IMPACT_ASSESSMENT.md)
- [Compatibility Strategy](ADR-029-MAPBACKEND_STRATEGY/10_COMPATIBILITY_STRATEGY.md)
- [Alternatives](ADR-029-MAPBACKEND_STRATEGY/11_ALTERNATIVES.md)
- [References](ADR-029-MAPBACKEND_STRATEGY/12_REFERENCES.md)
- [Appendix](ADR-029-MAPBACKEND_STRATEGY/13_APPENDIX.md)
- [Version History](ADR-029-MAPBACKEND_STRATEGY/14_VERSION_HISTORY.md)

---

For cross-links and navigation, use the section index above.

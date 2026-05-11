---
Status: stable
Date: 2026-04-14
---

# ADR-040: Package Topology and Canonical Host Convergence

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-04-11
- **Updated**: 2026-04-11
- **Latest Version**: 1.2
- **Scope**: [di-effect](../../../README.md) / Global / Package Topology
- **Constraints**: See [ADR-039 Constraints][ref-1]
- **Last Updated**: 2026-04-11
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines which current top-level packages remain active hosts,
> which are migration residue, and how the live machine SSOT describes them. It narrows and
> operationalizes the ecosystem layout from [ADR-020](adr-020-enterprise-architecture.md) using the
> repo-wide kernel constraints from [ADR-039][ref-2].

[ref-1]: adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md#constraints
[ref-2]: adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md

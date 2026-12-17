---
subject: di-effect:decision:visualization
role: decision
state: canonical
decision_id: DR-0019
decision_status: superseded
date: 2026-01-21
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/graph/core.py
    - ../../packages/di-effect-core/src/di_effect_core/graph/stats.py
  superseded_by: DR-0018
  formerly: ADR-019
  restored_from: f8e230f3f:docs/decisions/adr/archive/adr-019-visualization.md
---

# DR-0019: Dependency Graph Visualization

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Decision Version**: 3.0
- **Scope**: di-effect-core / Module / graph tooling
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](README.md)

> **Boundary Statement**: Superseded by ADR-018; retained only as a historical pointer.
>
> **Ops Note**: Core returns data only; rendering and storage are caller responsibilities (ADR-011).
>
> **Release Gate**: Not applicable (superseded).
>
> **Usage**: Use ADR-018 as the SSOT for graph export, statistics, and visualization metadata.

---

## Table of Contents

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)

**Continued**:

- [References](#references)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

Visualization was originally specified separately from export semantics, creating duplication and
drift risk.

---

## Problem Statement

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

**Core Question**: Should visualization and statistics be defined separately from graph export
semantics?

### First-Principles Requirements: Invariants

- **No I/O in core**: Visualization exports must return data only (ADR-011).
- **Single SSOT**: Export and visualization metadata must not diverge.
- **Deterministic output**: Graph metadata must be stable for diffing.

---

## Constraints

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

- **Runtime**: Active Python window; CI matrix SSOT in `tox.ini` `envlist`
  (see tox.ini).
- **Backports**: Runtime backports in ADR-008; typing backports use `typing_extensions`.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../pyproject.toml).
- **SSOT**: Graph export and visualization metadata are defined in ADR-018.

---

## Decision

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

**Superseded by ADR-018**: Graph export formats, statistics, and visualization metadata are defined
as a single SSOT in ADR-018. This ADR remains only as a historical pointer.

---

## Rationale

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

- **Reduce drift**: Separate visualization and export specs created duplicate definitions.
- **Operational clarity**: ADR-018 already owns export and statistics boundaries.
- **Maintenance cost**: One ADR is cheaper to keep accurate.

---

## Impact Assessment

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

### Advantages

- **Single SSOT**: Eliminates duplication between visualization and export semantics.

### Risks and Mitigations

| Risk             | Impact    | Level | Mitigation                              |
| ---------------- | --------- | ----- | --------------------------------------- |
| Prior references | Confusion | Low   | Retain this ADR as a pointer to ADR-018 |

---

## Alternatives

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

1. **Keep visualization separate**: Rejected due to duplication and drift risk.
1. **Fold into ADR-018 (chosen)**: Keeps export and visualization metadata consistent.

---

## References

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

- **ADR-018**: Dependency graph export format (SSOT)
- **ADR-011**: Observability strategy

---

## Decision Change Ledger

> Superseded by [DR-0018](dr-0018-graph-persistence.md) on 2026-01-21. This record no longer
> governs.

| Version | Date       | Change Class | Authority Delta                              | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | -------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 3.0     | 2026-01-26 | Superseded   | Restore ADR template sections and invariants | Transfers current authority to the superseding decision record.    | [Decision](#decision) + [Rationale](#rationale)                 |
| 1.0     | 2026-01-21 | Accepted     | Initial visualization interface              | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

---
id: ADR-000-short-slug
kind: ADR
status: Draft
owner: architecture-committee
date: YYYY-MM-DD
decision_version: 1.0
decision_changed: YYYY-MM-DD
record_reviewed: YYYY-MM-DD
summary: '[one-line summary]'
supersedes:
superseded_by:
links:
---

# ADR-000: [English Title]

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0 | P1 | P2
- **Status**: Draft
- **Decision Date**: YYYY-MM-DD
- **Decision Version**: 1.0
- **Decision Change Date**: YYYY-MM-DD
- **Record Review Date**: YYYY-MM-DD
- **Scope**: [System] / [Core | Module | Global] / [Subsystem]
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: \[One sentence describing the boundary (avoid duplication with "Scope";
> explicitly exclude prior systems if relevant)\]
>
> **Ops Note**: \[If dual-path/soft dependency is used, point to Compatibility Strategy or state
> critical requirements\]
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: \[Start from invariants and assumptions, then constraints and design; state explicit
> in/out-of-scope; remove optional sections instead of labeling them; keep owner references\]
>
> **Operating Model**: Follow
> [Decision Record Operating Model][guide-decision-record-operating-model].
>
> **Authoring Command**: Prefer
> `di-effect docs decision create ADR --title "..." --decision-date YYYY-MM-DD` for new records.

---

## ADR Seed - Minimal

Use this as a fast-start checklist, then expand into full sections below.

```text
Title:
Scope: Core | Extension
Type: New | Update | Deprecation
Problem:
Decision:
Constraints:
Non-goals:
Fact owner and references:
Compatibility impact:
Migration + rollback plan:
Acceptance gates (performance checks):
```

Trigger checklist (create an ADR if any apply):

- Core semantics or boundary change (Result/Effect/Computation/Injector)
- Public API change or new error type
- Python runtime boundary change (stdlib usage, direct dependencies, or extension policy)
- Performance budget or observability contract change
- New extension DSL or adapter contract

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Compatibility Strategy](#compatibility-strategy)
- [Overall Score](#overall-score)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

\[2-3 short paragraphs for business/technical background and long-term evolution goals; avoid
repetition\]

---

## Problem Statement

**Core Question**: [One sentence that precisely states the problem]

### First-Principles Requirements - Invariants

> Only the design's intrinsic properties belong here. Environment, dependencies, and version limits
> go to "Constraints".

- **Semantic invariant**: [Must-hold mathematical/logical property]
- **Behavioral invariant**: [Hard constraint on I/O or state evolution]

### Functional Requirements

- **Requirement 1**: [One sentence]
- **Requirement 2**: [One sentence]
- **Requirement 3**: [One sentence]

### Assumptions

- **Assumption 1**: [Explicit usage or environment assumption]
- **Assumption 2**: [...]

### Non-Goals

- **Non-goal 1**: [Explicitly excluded capability]
- **Non-goal 2**: [...]

### Performance and Stability Targets

**Budget note**: Targets are centralized in the performance-target authority. This ADR defines which
budgets apply; do not duplicate target values here.

---

## Constraints

- **Compatibility**: \[Python version range; runtime and portability lanes are defined in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [`tox.ini`](../../../../tox.ini) are projections\]
- **Typing portability**: \[Use stdlib typing surfaces directly; future typing-backport use requires
  a new governed Python portability contract; do not add runtime backport wrappers\]
- **Project Standard**: \[e.g., direct `attrs.frozen` imports with package-local dependency; see
  [Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]\]
- **Dependency Versions**: \[Minimums + key dependencies; pins/ranges are owned by
  [`pyproject.toml`](../../../../pyproject.toml) and lock files\]
- **Version Policy**: [Old versions pinned, newer versions use ranges; see dependency constraints]
- **Owner surfaces**: [Dependencies/compatibility/versions/CI only referenced here, not duplicated]

---

## Decision

**Selected Approach**: [Approach name or combination]

### Key Properties Coverage

| Invariant              | How the design guarantees it |
| ---------------------- | ---------------------------- |
| [Semantic invariant]   | [Design/constraint/proof]    |
| [Behavioral invariant] | [Design/constraint/test]     |

### Key Object Mapping - Authority

> This table should include only objects in scope and avoid cross-layer duplication.

| Component     | Data Structure | Rationale   |
| ------------- | -------------- | ----------- |
| [Component A] | [Structure]    | [Rationale] |
| [Component B] | [Structure]    | [Rationale] |

**Notes**: [Scope mutability, hybrid strategy, or single-point clarifications]

---

## Rationale

> Each option must explicitly address which invariants it satisfies or violates.

### [Option/Technology A]

- **Strengths**: [...]
- **Constraints**: [...]

### [Option/Technology B]

- **Strengths**: [...]
- **Constraints**: [...]

---

## Selection Guidance

### Decision Tree

Label rule: keep Mermaid labels single-line; shorten text or split nodes. Do not use HTML line
breaks in labels.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Component review]) --> Q1{Question 1?}
 Q1 -->|Yes| A1[Option A]
 Q1 -->|No| Q2{Question 2?}
 Q2 -->|Yes| A2[Option B]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Start terminal
```

### Derivation Steps

1. [Invariant/constraint] -> [Design/structure]
1. [Invariant/constraint] -> [Design/structure]
1. [Invariant/constraint] -> [Design/structure]

---

## Architecture Boundary

Label rule: keep Mermaid labels single-line; shorten text or split nodes. Do not use HTML line
breaks in labels.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 A1["Component A"]:::core
 A2["Component B"]:::core
 A1 --> A2
 end
 subgraph Boundary["Boundary"]
 direction TB
 B1["Component C"]:::boundary
 B2["Component D"]:::boundary
 B1 --> B2
 end
 subgraph User["User"]
 direction TB
 U1["Business object"]:::user
 U2["Plugin/ext data"]:::user
 U1 --> U2
 end
 A2 --> B1 --> U1
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Boundary fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 Core --> Boundary --> User
```

**Isolation Mechanism**: [One sentence describing boundary rules]

---

## Impact Assessment

### Advantages

- **Advantage 1**: [Technical/business value]
- **Advantage 2**: [...]

### Risks and Mitigations

| Risk     | Impact   | Level             | Mitigation   |
| -------- | -------- | ----------------- | ------------ |
| [Risk 1] | [Impact] | [High/Medium/Low] | [Mitigation] |
| [Risk 2] | [Impact] | [High/Medium/Low] | [Mitigation] |

### Performance Conclusion

System and performance check results are in
[Performance and Test Results](#performance-and-test-results). If there are no performance targets
or checks, remove this section and "Acceptance". If only partial performance checks exist, state
coverage and gaps; keep targets owned by this ADR. If you use estimates, label them explicitly and
describe the method; prefer measured data.

**Acceptance**: Implementation stage only.

1. [CI install covers all supported versions]
1. [Fast path / optional dependency install + wheels coverage]
1. [Fallback path auto-degrade + core tests pass]
1. [Performance regression thresholds enforced in CI]
1. [Parity/property tests for dual-path or multi-backend behavior]

### Cost and Scope

- **Development cost**: [...]
- **Maintenance cost**: [...]
- **Impact scope**: [Modules/ADRs]

---

## Compatibility Strategy

Remove this section if not applicable.

**Dual-path strategy (if applicable)**:

- **Fast path**: [High-performance backend; optional dependency or C extension]
- **Fallback path**: [Auto-degrade when no extension/no wheels/CI constraints]
- **Unified interface**: [MapBackend or equivalent abstraction with consistent semantics]
- **Dependency policy**: \[Default uses fallback; extras enable fast path; versions per
  Constraints\]
- **Selection rule**: [Feature detection, caching, or explicit configuration for backend choice]

---

## Overall Score

Remove this section if scoring is not needed.

**Scoring model (weighted)**:

| Dimension     | Weight |
| ------------- | -----: |
| [Dimension A] |   0.30 |
| [Dimension B] |   0.30 |
| [Dimension C] |   0.20 |
| [Dimension D] |   0.20 |

**Constraint**: Weights must sum to 1.0.

| Dimension     | Score | Notes   |
| ------------- | ----: | ------- |
| [Dimension A] |   9.0 | [Notes] |
| [Dimension B] |   9.0 | [Notes] |
| [Dimension C] |   9.0 | [Notes] |
| [Dimension D] |   9.0 | [Notes] |

### Overall Score\*\*: \*\*[X.X / 10]

**Scoring prerequisites (design stage)**:

- [Compatibility strategy and consistency constraints defined]
- [Performance check process and regression gates defined]
- [Ops acceptance checklist defined]
- [Each score item maps to "Key Properties Coverage" or test evidence]

**Scoring note (implementation stage)**:

- [If acceptance is not met, the score is reduced or re-evaluated]

**Primary deductions**:

- [Supply chain/ops risk]
- [Acceptance not met in implementation]

---

## Alternatives

| Option     | Assessment     | Conclusion        |
| ---------- | -------------- | ----------------- |
| [Option A] | [One sentence] | [Why not adopted] |
| [Option B] | [One sentence] | [Why not adopted] |

---

## References

- **ADR-000**: [Relation/Dependency note]
- **Official documentation**: [Canonical reference link]

---

## Appendix

> Keep the main body concise. Put prototypes, performance checks, and proofs here.

### Design Prototypes

```python
# Representative prototype code (only key points)
```

### Performance and Test Results

**Test Environment**:

- [System/OS/arch]
- [CPU/Memory/Storage (if applicable)]
- [Python version/virtual environment]

**Reproduction Steps**:

- [Install dependencies]
- [Run performance check script/command]

**Statistics**:

- [Sample size/repeats/metrics (e.g., median/p95)]

**Measured Results**:

| Performance check | Measured | Status    |
| ----------------- | -------: | --------- |
| [Item A]          | [Result] | PASS/FAIL |

**Micro performance check** (unit: us/op):

| Operation     | Time (us/op) | Notes   |
| ------------- | -----------: | ------- |
| [Operation A] |      [Value] | [Notes] |

**Notes**: [Numbers vary by hardware and environment; re-run locally]

### Other Notes

[Migration details/proofs/extensions]

---

## Author Checklist

- [ ] Refresh generated ADR/DEC indexes and dependency maps with `di-effect docs decision refresh`.
- [ ] For semantic updates after acceptance, run
  `di-effect docs decision transaction --from-version ...`, review the planned transition, then
  rerun with `--apply`.
- [ ] Run `di-effect docs check quality adr-metadata`.
- [ ] Run `di-effect docs check quality adr-code-links`.
- [ ] Run `di-effect docs check quality decision-integrity`.
- [ ] Run `di-effect docs check quality decision-conflicts`.
- [ ] Run `di-effect docs check quality decision-family-symmetry`.
- [ ] Run `di-effect docs check quality decision-boundary`.

---

## Decision Change Ledger

This ledger records semantic changes to the ruling, not editorial maintenance. Use reverse
chronological order. Record minor versions only (`X.Y`); editorial-only changes update
`Record Review Date` without adding a ledger row.

For semantic updates after acceptance, use `di-effect docs decision transaction --from-version ...`
first, then rerun with `--apply`. The lower-level `di-effect docs decision update` command remains
available for scripted update workflows that already provide an explicit `--dry-run` or reviewed
write path. Evidence must point to a resolvable body section, spec, proof, registry, or review
artifact. Authority Delta must state the concrete authority change.

Before closeout, run `di-effect docs check quality decision-version-guard` and regenerate derived
decision artifacts with `di-effect docs check quality decision-artifacts --update-derived`.

| Version | Date       | Change Class | Authority Delta                      | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------ | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 2.1     | YYYY-MM-DD | Clarified    | Consolidation and consistency rollup | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                 |
| 2.0     | YYYY-MM-DD | Amended      | Major upgrade or restructure         | Changes active ruling while preserving the decision identity.      | repo/path/to/proof.md#heading-anchor                            |
| 1.0     | YYYY-MM-DD | Accepted     | Initial ruling                       | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[guide-decision-record-operating-model]: ../../../guides/reference/decision-record-operating-model.md
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate

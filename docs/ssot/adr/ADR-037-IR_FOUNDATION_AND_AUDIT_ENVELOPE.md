# ADR-037: Unified IR Foundation and Audit Envelope

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-02-26
- **Updated**: 2026-02-26
- **Latest Version**: 1.0
- **Scope**: di-effect-data / Extension / IR + Governance
- **Constraints**: See [Constraints](#constraints)
- **Last Updated**: 2026-02-26
- **Reference map**:
  [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR introduces an extension-level IR substrate and audit envelope;
> the core runtime semantics (Result/Effect/Computation/Injector) remain unchanged.
>
> **Ops Note**: A dual-path strategy is required to keep legacy execution stable while IR artifacts
> are generated and validated.
>
> **Usage**: Start from invariants, then constraints, then design. Keep governance and audit fields
> explicit; do not embed vendor runtimes in core.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Impact Assessment](#impact-assessment)
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Version History](#version-history)

---

## Background

The data platform relies on a deterministic Spec/Plan/Runner substrate for pipeline execution and
adapter parity. As integrations expand across Python and Rust engines, consistent semantics and
auditability require a single IR truth that is independent from any execution backend.

Governance requirements in quantitative platforms mandate immutable, traceable execution evidence
and strict separation between business logic and policy enforcement. A unified IR substrate with a
mandatory audit envelope provides the foundation to meet those requirements without altering core
runtime semantics.

---

## Problem Statement

**Core Question**: What is the minimal, deterministic IR substrate that enables cross-engine
execution (Python + Rust) and audit-grade governance without changing core semantics?

### First-Principles Requirements - Invariants

- **Semantic invariant**: The IR is the single source of truth for pipeline and query semantics.
- **Determinism invariant**: Canonical encoding and hashing are stable for identical inputs.
- **Governance invariant**: Every execution is wrapped in an audit envelope with required fields.

### Functional Requirements

- **Pipeline IR**: Canonical representation of pipeline structure and metadata.
- **Query IR**: Substrait logical plans for relational steps.
- **Audit envelope**: Required fields for traceability and policy enforcement.
- **CAS storage**: Hash-addressed artifacts for IR and audit payloads.
- **Dual-path**: Legacy execution remains available during migration.

### Assumptions

- Initial implementation is Python-first; Rust is optional for acceleration later.
- Substrait coverage starts with a minimal logical subset and expands over time.
- Core runtime semantics remain unchanged (ADR-002/ADR-023/ADR-028).

### Non-Goals

- Embedding a vendor runtime or orchestration engine into core.
- Replacing DolphinDB or forcing it to execute Substrait directly.
- Requiring a full physical-plan optimizer in the first iteration.

### Performance and Stability Targets

Targets are defined in SSOT performance guides. This ADR defines which budgets apply; do not
duplicate target values here.

---

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix is SSOT in `tox.ini`.
- **Core boundary**: No changes to Result/Effect/Computation/Injector semantics.
- **Optional deps**: Heavy dependencies must remain in extensions or extras.
- **SSOT**: Policy keys are owned by `di_effect_data/policy/registry.toml` and Appendix A.
- **Documentation**: New SSOT docs must be registered in `docs/ssot/REGISTRY.md`.

---

## Decision

**Selected Approach**: Introduce a unified IR foundation (Pipeline IR + Substrait logical Query IR)
with a mandatory audit envelope, stored in content-addressable storage, and executed via a
compatibility dual-path during migration.

### Key Properties Coverage

| Invariant             | How the design guarantees it                           |
| --------------------- | ------------------------------------------------------ |
| Semantic invariant    | Pipeline IR + Query IR are the sole semantic artifacts |
| Determinism invariant | Canonical encoding + stable hashing                    |
| Governance invariant  | Audit envelope required on every execution             |

### Key Object Mapping - SSOT

| Component      | Data Structure                     | Rationale                                 |
| -------------- | ---------------------------------- | ----------------------------------------- |
| Pipeline IR    | Canonical JSON / schema            | Deterministic pipeline semantics          |
| Query IR       | Substrait logical plan             | Cross-engine relational semantics         |
| Audit envelope | Structured payload + required keys | Governance and traceability               |
| CAS artifact   | Hash-addressed JSON/bytes          | Immutable evidence                        |
| IR mode        | `legacy`, `shadow`, `ir_first`     | Safe migration without breaking execution |

**Notes**:

- Core runtime remains unchanged; all IR work is extension-level.
- Query IR is logical-only in the initial phase; physical plans are engine-owned.

---

## Rationale

### Unified IR + Audit Envelope (Selected)

- **Strengths**: Single semantic truth, cross-engine portability, audit-grade traceability.
- **Constraints**: Requires new tooling and adapter paths; staged migration needed.

### Orchestrator-native DSLs (Not selected)

- **Strengths**: Quick integration per orchestrator.
- **Constraints**: Semantic drift, inconsistent governance, no cross-engine parity.

### Custom Query IR (Not selected)

- **Strengths**: Tailored to domain.
- **Constraints**: High maintenance cost, low ecosystem interoperability.

---

## Impact Assessment

### Advantages

- **Unified semantics**: IR becomes the only source of truth across adapters and engines.
- **Auditability**: Hash-addressed artifacts enable deterministic trace and replay.
- **Migration safety**: Dual-path execution allows phased adoption.

### Risks and Mitigations

| Risk                    | Impact            | Level  | Mitigation                         |
| ----------------------- | ----------------- | ------ | ---------------------------------- |
| Adapter complexity      | Increased effort  | Medium | Stage IR rollout, limit scope      |
| Substrait coverage gaps | Partial execution | Medium | Use compute units for gaps         |
| Governance overhead     | Slower onboarding | Medium | Tooling + defaults for base policy |

### Cost and Scope

- **Development cost**: Medium-high initial investment, reduced long-term drift.
- **Maintenance cost**: Medium, driven by adapter updates and schema evolution.
- **Impact scope**: di-effect-data, di-effect-dataeng, di-effect-governance, adapters.

---

## Compatibility Strategy

**Dual-path strategy**:

- **Legacy path**: Current execution without IR enforcement.
- **Shadow path**: Generate IR + envelope, but execute legacy.
- **IR-first path**: Execute from IR for selected pipelines.
- **Selection rule**: Controlled by `IR_MODE` configuration.

---

## Alternatives

| Option                    | Assessment                                   | Conclusion  |
| ------------------------- | -------------------------------------------- | ----------- |
| Orchestrator-native specs | Fast per engine, high drift                  | Not adopted |
| Custom query IR           | High control, low ecosystem interoperability | Not adopted |
| Physical IR first         | High complexity, premature optimization      | Not adopted |

---

## References

- **ADR-034**: Pipeline DSL Extension Contract
- **ADR-035**: Orchestration Adapter Contract
- **ADR-027**: Hook Contracts and Event Taxonomy
- **SSOT**: `docs/ssot/guides/data-platform/13_SPEC_PLAN_RUNNER.md`

---

## Version History

| Version | Date       | Change                                   |
| ------- | ---------- | ---------------------------------------- |
| 1.0     | 2026-02-26 | Initial IR foundation and audit envelope |

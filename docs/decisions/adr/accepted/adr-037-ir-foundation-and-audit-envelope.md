---
id: ADR-037-ir-foundation-and-audit-envelope
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-02-26
decision_version: 1.1
decision_changed: 2026-02-27
record_reviewed: 2026-05-13
summary: Unified IR Foundation and Audit Envelope
supersedes:
superseded_by:
links:
---

# ADR-037: Unified IR Foundation and Audit Envelope

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-02-26
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-02-27
- **Scope**: [di-effect-data](../../../../packages/di-effect-data/README.md) / Extension / IR +
  Governance
- **Constraints**: See [Constraints](#constraints)
- **Record Review Date**: 2026-05-13
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR introduces an extension-level IR substrate and audit envelope;
> the core runtime semantics
> ([`Result`](../../../../packages/di-effect-core/src/di_effect_core/result/base.py) /
> [`Effect`](../../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py) /
> [`Computation`][implementation-core-implementation] /
> [`Injector`][implementation-variants-implementation]) remain unchanged.
>
> **Ops Note**: Dual-path execution has been retired; IR emission is mandatory.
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
- [Decision Change Ledger](#decision-change-ledger)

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

### Assumptions

- Initial implementation is Python-first; Rust is optional for future acceleration.
- Substrait coverage starts with a minimal logical subset and expands over time.
- Core runtime semantics remain unchanged ([ADR-002](adr-002-effect-five-layer.md),
  [ADR-023](adr-023-result-type-definition.md), [ADR-028](adr-028-error-channel-policy.md)).

### Non-Goals

- Embedding a vendor runtime or orchestration engine into core.
- Replacing DolphinDB or forcing it to execute Substrait directly.
- Requiring a full physical-plan optimizer in the first iteration.

### Performance and Stability Targets

Targets are defined in SSOT performance guides. This ADR defines which budgets apply; do not
duplicate target values here.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Core boundary**: No changes to
  [`Result`](../../../../packages/di-effect-core/src/di_effect_core/result/base.py) /
  [`Effect`](../../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py) /
  [`Computation`][implementation-core-implementation] /
  [`Injector`][implementation-variants-implementation] semantics.
- **Optional deps**: Heavy dependencies must remain in extensions or extras.
- **SSOT**: Policy keys are owned by
  [`di_effect_data/pkgdata/policy/registry.toml`][registry-policy-registry-config] and
  [Policy DSL - Metadata Keys][guide-appendix-policy-dsl-metadata-keys].
- **Documentation**: New SSOT docs must be registered in
  [REGISTRY - Document Registry (SSOT)](../../../operations/registry-guide.md).

---

## Decision

**Selected Approach**: Introduce a unified IR foundation (Pipeline IR + Substrait logical Query IR)
with a mandatory audit envelope, stored in content-addressable storage, and enforced as the single
execution path.

### Key Properties Coverage

| Invariant             | How the design guarantees it                           |
| --------------------- | ------------------------------------------------------ |
| Semantic invariant    | Pipeline IR + Query IR are the sole semantic artifacts |
| Determinism invariant | Canonical encoding + stable hashing                    |
| Governance invariant  | Audit envelope required on every execution             |

### Key Object Mapping - SSOT

| Component      | Data Structure                     | Rationale                         |
| -------------- | ---------------------------------- | --------------------------------- |
| Pipeline IR    | Canonical JSON / schema            | Deterministic pipeline semantics  |
| Query IR       | Substrait logical plan             | Cross-engine relational semantics |
| Audit envelope | Structured payload + required keys | Governance and traceability       |
| CAS artifact   | Hash-addressed JSON/bytes          | Immutable evidence                |
| IR enforcement | Always-on IR emission              | Remove migration switches         |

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
- **Enforcement**: IR emission is mandatory, reducing drift during execution.

### Risks and Mitigations

| Risk                    | Impact            | Level  | Mitigation                         |
| ----------------------- | ----------------- | ------ | ---------------------------------- |
| Adapter complexity      | Increased effort  | Medium | Stage IR rollout, limit scope      |
| Substrait coverage gaps | Partial execution | Medium | Use compute units for gaps         |
| Governance overhead     | Slower onboarding | Medium | Tooling + defaults for base policy |

### Cost and Scope

- **Development cost**: Medium-high initial investment, reduced long-term drift.
- **Maintenance cost**: Medium, driven by adapter updates and schema evolution.
- **Impact scope**: [di-effect-data](../../../../packages/di-effect-data/README.md),
  [di-effect-governance](../../../../packages/di-effect-governance/README.md), adapters.

---

## Compatibility Strategy

IR emission is mandatory and attached to every pipeline execution/export. There is no IR mode
switch; failures in IR emission are treated as errors.

---

## Alternatives

| Option                    | Assessment                                   | Conclusion  |
| ------------------------- | -------------------------------------------- | ----------- |
| Orchestrator-native specs | Fast per engine, high drift                  | Not adopted |
| Custom query IR           | High control, low ecosystem interoperability | Not adopted |
| Physical IR first         | High complexity, premature optimization      | Not adopted |

---

## References

- [ADR-034](adr-034-pipeline-dsl-specification.md): Pipeline DSL Extension Contract
- [ADR-035](adr-035-orchestration-adapter-contract.md): Orchestration Adapter Contract
- [ADR-027](adr-027-hook-contracts.md): Hook Contracts and Event Taxonomy
- **SSOT**: [Data Platform - Spec/Plan/Runner Architecture][guide-spec-plan-runner]

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                  | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------------------ | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 1.1     | 2026-02-27 | Amended      | Remove dual-path IR modes; IR emission mandatory | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                 |
| 1.0     | 2026-02-26 | Accepted     | Initial IR foundation and audit envelope         | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[guide-appendix-policy-dsl-metadata-keys]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
[guide-spec-plan-runner]: ../../../guides/data-platform/spec-plan-runner.md
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/computation/core.py
[implementation-variants-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
[registry-policy-registry-config]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml

# Spec: IR Governance and Cross-language Consistency

---

## Subject: governance-consistency

---

## ADDED Requirements (cross-language-canonicalization)

### Requirement: REQ-IR-001

The system MUST emit IR-first audit evidence.

#### Scenario: enforce-ir-audit-metadata

- When a pipeline is executed using `IRRunner`.
- Then the runner MUST emit an `AuditEnvelope` containing the structural `cas_hash`.
- And the data platform policy MUST verify that the hash is present for audit consistency.

---

## Subject: cross-language-canonicalization

---

## ADDED Requirements

### Requirement: REQ-IR-002

The system MUST support Rust-backed IR hashing.

#### Scenario: rust-backed-canonical-hash

- When `di-effect-ir-canonicalizer` is installed.
- Then `canonicalize_ir` MUST delegate to the Rust engine for performance and consistency.
- And the result MUST match the expected deterministic SHA-256 hash.

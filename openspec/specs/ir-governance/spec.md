# ir-governance Specification

## Purpose

Intermediate Representation governance for deterministic canonicalization, hashing parity, and
cross-language consistency. This capability owns IR structure and digest truth so Python and Rust
implementations can be checked against the same semantic contract without moving ownership into
provider runtimes.

---

## Requirements

### Requirement: REQ-IR-002

The system MUST support Rust-backed IR hashing.

#### Scenario: rust-backed-canonical-hash

- When `di-effect-ir-canonicalizer` is installed.
- Then `canonicalize_ir` MUST delegate to the Rust engine for performance and consistency.
- And the result MUST match the expected deterministic SHA-256 hash.

### Requirement: Bit-Identical Recursive Sorted Hashing

IR canonicalization MUST use a recursive sorted key strategy for JSON stability. Cross-language
hashing MUST produce bit-identical SHA-256 digests for equivalent logical plans across Python and
Rust.

#### Scenario: Recursive Sorted Hashing Parity

- GIVEN a nested JSON object with non-sorted keys
- WHEN canonicalized by the Rust engine and Python engine
- THEN the output strings MUST have all keys at all levels sorted alphabetically
- AND both SHA-256 digests MUST be identical

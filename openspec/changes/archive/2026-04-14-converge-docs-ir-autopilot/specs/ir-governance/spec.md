# Spec Delta: IR Governance

## Capability: `ir-governance`

---

## ADDED Requirements

### Requirement: Bit-Identical Recursive Sorted Hashing

IR canonicalization MUST use a recursive sorted key strategy for JSON stability. Cross-language hashing MUST produce bit-identical SHA-256 digests for equivalent logical plans across Python and Rust.

#### Scenario: Recursive Sorted Hashing Parity

- GIVEN a nested JSON object with non-sorted keys
- WHEN canonicalized by the Rust engine and Python engine
- THEN the output strings MUST have all keys at all levels sorted alphabetically
- AND both SHA-256 digests MUST be identical

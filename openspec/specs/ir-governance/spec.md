# ir-governance Specification

## Purpose
TBD - created by archiving change ir-execution-stages-3-4. Update Purpose after archive.
## Requirements
### Requirement: REQ-IR-002
The system MUST support Rust-backed IR hashing.

#### Scenario: rust-backed-canonical-hash
- When `di-effect-ir-canonicalizer` is installed.
- Then `canonicalize_ir` MUST delegate to the Rust engine for performance and consistency.
- And the result MUST match the expected deterministic SHA-256 hash.


# Proposal: IR Execution Plan Stage 3 and Stage 4

---

## Why

Stage 3 (Governance Consistency) and Stage 4 (Cross-language Canonicalization) are the key steps towards a robust, engine-agnostic data platform.

- Stage 3 ensures that every pipeline execution is audit-compliant and its lineage is verifiable via IR hashes.
- Stage 4 bridges the Python-to-Rust boundary to enable native execution and cross-language consistency.

---

## What Changes

In scope:
- Define audit envelope policies in `di_effect_data/policy`.
- Implement IR-to-Audit-Envelope mapping logic.
- Deliver Rust canonicalizer crate and FFI boundary for Python.
- Integrate Substrait logical subset for cross-language query encoding.
- Enable DataFusion as a secondary engine candidate.

Out of scope:
- Full replacement of the Python-based query runner in this slice (keep as primary).
- Implementing Stage 5 (Conformance Optimization) in this slice.

---

## Capabilities

### New Capabilities

- `ir-governance`: change=implement audit-compliant governance and cross-language Rust bridge for IR-first execution; subject=governance-consistency; reuse=extend; facet:lifecycle=runtime; facet:surface=schema; facet:consumer=agent,human; facet:authority=repo-local; primary invariant=IR structure and hashing consistency; reason=Enables engine-agnostic execution and cross-language parity.

### Modified Capabilities

None.

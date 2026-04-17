# Design: IR Governance and Rust Bridge

---

## Overview

This change implements audit-compliant governance and a cross-language Rust bridge for IR-first execution.

---

## Architecture

1. Structural hashing of IR payloads using SHA-256.
1. An audit envelope system that wraps execution results with governance metadata.
1. A Rust crate (`di-effect-ir-canonicalizer`) providing high-performance canonical hashing.
1. Python FFI bridge to call the Rust canonicalizer.

---

## Implementation Details

- Audit envelope defined in `di_effect_core.ir.audit`.
- `IRRunner` emits audit evidence on every execution.
- Rust-based hashing available as an optional optimization.

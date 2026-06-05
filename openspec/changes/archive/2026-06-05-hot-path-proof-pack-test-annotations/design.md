# Design: hot-path-proof-pack-test-annotations

---

## Context

The native hot-path proof-pack tests build canonical `NativeHotPathProofPack` and
`HotPathCarrierDecision` records. These helpers are not generic fixtures; they are the typed proof
surface used by the strict quality lane to keep carrier-role evidence bounded.

## Decision

- Annotate `_valid_proof_pack` with `NativeHotPathProofPack`.
- Annotate `_valid_carrier_decisions` with `tuple[HotPathCarrierDecision, ...]`.
- Keep the test data unchanged.

## Boundary

This change is a typed test-boundary correction only. It does not alter production contract records,
hot-path proof-pack validation behavior, or runtime support claims.

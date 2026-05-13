# Tasks: Harden Decision Update Ledger

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Define the OpenSpec delta for decision-update ledger invariants.

---

## Implementation

- [x] 1.1 Require explicit decision update inputs that become ledger authority.
- [x] 1.2 Reject malformed, non-advancing, or duplicate decision versions before writing.
- [x] 1.3 Prepend the new ledger row while preserving prior ledger rows.

---

## Validation

- [x] 2.1 Add focused unit coverage for preservation and rejection cases.
- [x] 2.2 Run targeted ADR/DEC update, metadata, integrity, and OpenSpec checks.
- [x] 2.3 Run policy and local closeout.

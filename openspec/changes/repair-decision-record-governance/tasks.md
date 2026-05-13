# Tasks: Repair Decision Record Governance

---

## Status

- State: in-progress
- Progress: 12/13 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for ADR/DEC authority and DocOS registry boundaries.

---

## Implementation

- [x] 1.1 Add shared ADR/DEC operating model and audit evidence documents.
- [x] 1.2 Repair ADR/DEC metadata, decision versions, supersession edges, and DEC archive placement.
- [x] 1.3 Add shared decision-record metadata, implementation-link, and integrity checks.
- [x] 1.4 Extend DocOS registry synchronization for decision status and extended schema fields.
- [x] 1.5 Derive ADR/DEC reverse implementation-link tables from authored forward mappings.
- [x] 1.6 Replace ambiguous primary-record version history with the Decision Change Ledger schema.
- [x] 1.7 Add the closeout design and archive-readiness route.

---

## Validation

- [x] 2.1 Run targeted ADR/DEC, DocOS, pytest, ruff, module-layout, and policy validation.
- [x] 2.2 Confirm final changed-scope policy passes after the ledger and closeout design updates.
- [ ] 2.3 Archive the change after review with `di-effect repo openspec official archive`.

# Tasks: Guard canonical JSON rendering in proof-governed Python sources

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-03-31

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm canonical JSON escaping belongs to proof-baseline rather than a document-only change.

---

## Implementation

- [x] 1.1 Add tracked JSON-rendering policy inputs and package loader support.
- [x] 1.2 Add a changed-only JSON-rendering proof gate and wire it into policy and pre-commit.
- [x] 1.3 Normalize remaining source surfaces that explicitly disable canonical JSON escaping.

---

## Validation

- [x] 2.1 Run targeted unit and lint validation for the new policy and gate surfaces.
- [x] 2.2 Run spec and policy validation after the OpenSpec delta and hook wiring land.

---

## Closeout

- [x] 3.1 Archive the change after merge and synchronize any promoted live specs.

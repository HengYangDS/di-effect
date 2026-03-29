# Tasks: Enforce OpenSpec Routing Metadata

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-24

---

## Completed Work

---

## 1. Change Preparation

- [x] 1.1 Author proposal, design, and spec deltas for governance and quality.
- [x] 1.2 Confirm the routing metadata format to enforce for active changes.

---

## 2. Gate Enforcement

- [x] 2.1 Extend `check_openspec_change_completeness` to require structured routing
  metadata in proposal capability bullets.

- [x] 2.2 Add unit tests that cover missing `primary invariant=` and missing `via=`
  failures.

---

## 3. Guidance Alignment

- [x] 3.1 Update OpenSpec config, templates, and README guidance to show the structured
  metadata format.

- [x] 3.2 Re-run markdown formatting and validation for the affected OpenSpec docs.

---

## 4. Closeout

- [x] 4.1 Validate official and repo-local OpenSpec checks for the active change.
- [x] 4.2 Archive the completed change through the official lifecycle command.

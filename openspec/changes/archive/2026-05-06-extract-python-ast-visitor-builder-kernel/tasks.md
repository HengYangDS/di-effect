# Tasks: extract-python-ast-visitor-builder-kernel

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the remaining hotspot is repeated visitor lifecycle shell rather than visitor
  semantics.
- [x] 0.2 Route this slice to `proof-lane-execution` instead of opening a new capability.
- [x] 0.3 Keep DSL / rule-engine work explicitly out of scope.

---

## Implementation

- [x] 1.1 Refactor visitor-based collectors in `check_mapping_helper_usage.py` to reuse
  `collect_visitor_issues`.
- [x] 1.2 Remove local wrappers that only instantiate a visitor, run `visit`, and return issues.
- [x] 1.3 Add or adjust focused tests for shared visitor-builder behavior and preserved checker
  behavior.

---

## Validation

- [x] 2.1 Run focused `ruff check` and focused `pytest` for collector runtime and
  `check_mapping_helper_usage.py`.
- [x] 2.2 Run `openspec validate --changes` plus scoped `git diff --check` after artifacts land.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.

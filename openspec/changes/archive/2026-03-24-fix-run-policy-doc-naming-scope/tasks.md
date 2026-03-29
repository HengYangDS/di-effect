# Tasks: Fix run_policy doc naming scope

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-03-28

---

## Completed Work

---

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in [OpenSpec governance-oriented spec group](../../../specs/README.md#governance-oriented)
- [x] 1.3 Capture technical approach in `design.md`

---

## 2. Policy Wiring

- [x] 2.1 Update `run_policy.py` to invoke `check_doc_naming.py --root docs/ssot` instead of scanning `docs/` globally
- [x] 2.2 Preserve the existing step wiring and argument flow for the rest of the policy lane

---

## 3. Validation

- [x] 3.1 Verify the doc naming check passes under the narrowed scope with no regressions in other policy steps

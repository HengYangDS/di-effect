# Tasks: Fix run_policy doc naming scope

## Status

- State: ready-for-implementation
- Progress: 3/6 completed
- Last Updated: 2026-03-24

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in `specs/governance/spec.md`
- [x] 1.3 Capture technical approach in `design.md`

## 2. Policy Wiring

- [ ] 2.1 Update `run_policy.py` to invoke `check_doc_naming.py --root docs/ssot` instead of scanning `docs/` globally
- [ ] 2.2 Preserve the existing step wiring and argument flow for the rest of the policy lane

## 3. Validation

- [ ] 3.1 Verify the doc naming check passes under the narrowed scope with no regressions in other policy steps

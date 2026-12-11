# Tasks

## 1. The record and its judge

- [x] 1.1 Add the `[[unpatched]]` table to the policy and `judge_unpatched` to `noxfile.py`. Done
      when a record whose advisory a finding on its package carries, with no fixed release, applies;
      and one that matches no finding, whose advisory a release fixes, whose advisory another package
      carries, or whose review date has passed fails and names why.
- [x] 1.2 State the rule in the policy's header and enforce it in both judges: a finding with a
      fixed release is repaired in the lock and never recorded. Done when `judge_exceptions` and
      `judge_unpatched` each fail on a recorded advisory that a release fixes.

## 2. The four records

- [x] 2.1 Record `PYSEC-2026-4403`, `-4404`, `-4405` and `-4406` on `orjson`, scoped to the
      `prefect` extra. Done when the `audit` session passes with those four and the one existing
      exception applied, and fails when one of the four records is removed.

## 3. Verification

- [ ] 3.1 Extend `tests/unit/repository/test_audit_policy.py` and run `mise run fix`, the `lint`,
      `imports`, `deps`, `types` sessions and `audit`. Done when each reports no finding.

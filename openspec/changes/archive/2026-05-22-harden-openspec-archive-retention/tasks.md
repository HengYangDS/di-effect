# Tasks: Harden OpenSpec Archive Retention

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-22

---

## Change Preparation

- [x] 0.1 Route archive trigger behavior to `change-lifecycle`.
- [x] 0.2 Route fast-policy retention coverage to `openspec-validation`.

---

## Implementation

- [x] 1.1 Run `repo.openspec.check.live-spec-diff` after successful official archive invocations.
- [x] 1.2 Add the live-spec diff guard to the governance policy catalog.
- [x] 1.3 Add focused unit coverage for archive post-check dispatch and fast policy coverage.
- [x] 1.4 Restrict live-spec removal authorization to exact headings in changed delta spec files.

---

## Validation

- [x] 2.1 Run targeted OpenSpec wrapper, policy catalog, and live-spec diff tests.
- [x] 2.2 Run OpenSpec validation and policy gates relevant to this batch.
- [x] 2.3 Reproduce the archive-compression failure and verify the hardened guard fails before
  restored live specs pass.

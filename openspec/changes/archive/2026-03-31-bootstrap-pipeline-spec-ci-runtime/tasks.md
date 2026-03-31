# Tasks: Bootstrap pipeline-spec CI runtime

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-03-31

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the scope is limited to hosted proof-lane prerequisites and pipeline-spec
  bootstrap ordering.

---

## Implementation

- [x] 1.1 Add explicit `pre-commit` bootstrap steps to hosted GitHub and GitLab `gitleaks` and
  `precommit` jobs.
- [x] 1.2 Defer `check_pipeline_specs` reporting imports until after repository bootstrap.
- [x] 1.3 Extend targeted regression coverage for direct file-path loading and hosted reporting
  metadata expectations.

---

## Validation

- [x] 2.1 Run targeted CI-template sync/check and pipeline-spec unit validation.

---

## Closeout

- [x] 3.1 Archive the change after the bootstrap follow-up lands on `dev`.

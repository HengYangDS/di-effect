# Tasks: Simplify Hosted Gitleaks Binary Lane

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-05-24

---

## Implementation

- [x] 1.1 Remove hosted gitleaks Python/pre-commit setup.
- [x] 1.2 Route scheduled hosted gitleaks to a full-repository binary scan.
- [x] 1.3 Keep ordinary hosted gitleaks on commit-range binary scans.
- [x] 1.4 Use a GitLab job-local Alpine image for hosted gitleaks.
- [x] 1.5 Regenerate hosted CI projections.

---

## Validation

- [x] 2.1 Update focused CI and gitleaks contract tests.
- [x] 2.2 Run focused tests, template sync, and GitLab local gitleaks proof.
- [x] 2.3 Run OpenSpec checks and fast policy.

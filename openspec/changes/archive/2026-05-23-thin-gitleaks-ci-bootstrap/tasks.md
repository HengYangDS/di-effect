# Tasks: Thin Gitleaks CI Bootstrap

---

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-05-24

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and proof-baseline routing.
- [x] 0.2 Record CI runtime evidence and thin-bootstrap design.

---

## Implementation

- [x] 1.1 Factor GitLab git checkout repair into a shared YAML anchor.
- [x] 1.2 Disable global before-script, after-script, and cache inheritance for GitLab `gitleaks`.
- [x] 1.3 Keep scheduled pre-commit full scans with only schedule-scoped pre-commit install.
- [x] 1.4 Add architecture-aware gitleaks binary download in GitHub and GitLab hosted CI.
- [x] 1.5 Regenerate hosted CI projections from `.config/ci` templates.
- [x] 1.6 Align hosted/local gitleaks pre-commit contract surfaces with the native scheduled
  pre-commit command.

---

## Validation

- [x] 2.1 Add unit tests for thin hosted `gitleaks` bootstrap.
- [x] 2.2 Run targeted CI template tests.
- [x] 2.3 Run GitLab local `gitleaks` proof and template sync checks.
- [x] 2.4 Run hosted/local gitleaks contract tests and fast policy.

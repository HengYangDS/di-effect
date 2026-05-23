# Tasks: Speed Up CI Gitleaks Scope

---

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-05-24

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm `proof-baseline` capability routing and delta spec coverage.
- [x] 0.3 Record the lightweight design and rollout trade-off.

---

## Implementation

- [x] 1.1 Gate GitHub Actions full-repository pre-commit gitleaks on scheduled runs.
- [x] 1.2 Gate GitLab CI full-repository pre-commit gitleaks on scheduled runs.
- [x] 1.3 Keep direct commit-range gitleaks binary scans in both hosted CI templates.
- [x] 1.4 Regenerate hosted CI projections from `.config/ci` templates.
- [x] 1.5 Add shared gitleaks false-positive configuration for policy registry schema keys.
- [x] 1.6 Point pre-commit, hosted CI, and the repo-local wrapper at the shared config.

---

## Validation

- [x] 2.1 Add unit tests for scheduled full-scan gating and commit-range scan retention.
- [x] 2.2 Run targeted CI template and OpenSpec validation before closeout.
- [x] 2.3 Run local gitleaks verification against the shared config.

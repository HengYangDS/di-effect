# Tasks: Fix YouTrack Admin Recovery Docstrings

---

## Status

- State: in_progress
- Progress: 7/8 completed
- Last Updated: 2026-04-07

---

## Completed Work

---

## 1. Change Preparation

- [x] 1.1 Capture the maintenance-only rationale in `proposal.md`
- [x] 1.2 Add one delta spec under the live capability route
- [x] 1.3 Capture the technical approach in `design.md`

---

## 2. Implementation

- [x] 2.1 Align helper docstrings in `youtrack_admin_recovery_verification.py`
- [x] 2.2 Align helper docstrings in `youtrack_hub_api.py`
- [x] 2.3 Normalize the policy-blocking path link in `tools/youtrack/README.md`

---

## 3. Validation

- [x] 3.1 Run pydoclint for the touched modules
- [ ] 3.2 Run `python -m scripts.run.run_policy --mode full` and confirm this
  change no longer introduces policy blockers
  Current result on 2026-04-07: touched-file validation passes, but full policy
  reaches pre-existing `Audit strict quality profiles` Ruff baseline drift on
  `dev`, outside this change scope.

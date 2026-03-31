# Tasks: Cover Root Startup In Compat Scan

---

## Status

- State: implemented
- Progress: 4/5 completed
- Last Updated: 2026-04-01

---

## Change Preparation

- [x] 0.1 Confirm the default compat-import proof surface leaves `repo_startup.py` uncovered when
  the extra-path policy omits it.

---

## Implementation

- [x] 1.1 Add `repo_startup.py` to the tracked compat-import extra-path policy.
- [x] 1.2 Keep the targeted compat-import policy proof aligned with the expanded default surface.

---

## Validation

- [x] 2.1 Run targeted pytest coverage for compat-import policy defaults and the default-scan proof.

---

## Closeout

- [ ] 3.1 Archive the change after merge and live spec synchronization.

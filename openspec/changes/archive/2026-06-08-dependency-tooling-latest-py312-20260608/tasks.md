# Tasks: Dependency And Tooling Latest Stable Refresh For Python 3.12+

---

## Status

- State: archived
- Progress: 17/17 completed
- Last Updated: 2026-06-08

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for resolver, hook, npm, CI, image, closeout, and remote CI
      boundaries.

---

## Phase 1: Inventory

- [x] 1.1 Inventory Python dependency authority surfaces and generated projections.
- [x] 1.2 Inventory pre-commit, npm, CI, pixi, and container image version surfaces.
- [x] 1.3 Record concrete resolver exceptions that prevent latest stable adoption.

---

## Phase 2: Python Dependency Refresh

- [x] 2.1 Upgrade direct Python dependencies and dev tooling authorities to latest stable
      Python 3.12+ compatible versions.
- [x] 2.2 Regenerate requirements projections and lockfiles from repository authorities.
- [x] 2.3 Verify dependency resolver and host-env readiness checks.

---

## Phase 3: Tooling And Runtime Refresh

- [x] 3.1 Upgrade pre-commit hook revisions through tagged stable autoupdate.
- [x] 3.2 Refresh LikeC4 npm package lock and verify npm reports no direct outdated packages.
- [x] 3.3 Refresh stable CI, pixi, and container runtime version surfaces where compatible.

---

## Phase 4: Local Closeout

- [x] 4.1 Run focused local gates for changed dependency/tooling surfaces.
- [x] 4.2 Archive the OpenSpec change and rerun post-archive OpenSpec gates.
- [x] 4.3 Commit the task branch and close it out locally with `--delete --promote-master`.

---

## Phase 5: Remote CI

- [x] 5.1 Push `dev` and `master` through the maintainer route.
- [x] 5.2 Verify remote GitLab CI passes for the final pushed SHA on both refs.

# Tasks: explain-transition-profile-gate-a

---

## Status

- State: archived
- Progress: 16/16 completed
- Last Updated: 2026-05-15

---

## Change Preparation

- [x] 0.1 Create a linked `task/*` worktree from current local `dev`.
- [x] 0.2 Confirm existing external governance profile contracts and CLI loader behavior.
- [x] 0.3 Scaffold the OpenSpec change and delta spec coverage.

---

## Design And Specs

- [x] 1.1 Add proposal, design, and task plan.
- [x] 1.2 Add kernel delta spec for static profile explanation.

---

## Implementation

- [x] 2.1 Add the governance-owned external profile loader.
- [x] 2.2 Refactor external governance runtime CLI to reuse the loader.
- [x] 2.3 Add transition profile explanation payload and summary helpers.
- [x] 2.4 Add `di-effect repo transition explain-profile`.
- [x] 2.5 Register the command-plane route.
- [x] 2.6 Add focused loader, explain, CLI, and command-plane tests.

---

## Validation

- [x] 3.1 Run targeted governance/tooling/CLI tests.
- [x] 3.2 Run Ruff lint and format checks on changed Python surfaces.
- [x] 3.3 Run OpenSpec completeness and official validation.
- [x] 3.4 Run changed-only runtime floor portability, governed Python, and module-layout checks.
- [x] 3.5 Archive the change and commit the slice after validation.

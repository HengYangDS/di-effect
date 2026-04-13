# Tasks: Make Host Env Substrate Self-Hosting

______________________________________________________________________

## Status

- State: archived
- Progress: 25/25 completed
- Last Updated: 2026-04-13

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the failure belongs to `kernel` bootstrap ownership instead of a new capability.
- [x] 0.2 Confirm the package layer should own host-env behavior and the script layer should stay
  thin.
- [x] 0.3 Confirm `mise` / `direnv` evaluation must be deferred until the substrate is singular.

______________________________________________________________________

## Implementation

- [x] 1.1 Rewrite `di_effect_tooling.repo.env_contract` so tracked host-env contract loading is
  stdlib-only.
- [x] 1.2 Keep canonical host-env behavior and status emission in
  `di_effect_tooling.repo.env_management`.
- [x] 1.3 Rewrite `scripts.env.manage_host_env` into a thin stdlib wrapper over the package owner.
- [x] 1.4 Move host-env logic tests to the package layer and keep script tests focused on wrapper
  behavior plus bare-interpreter proof.
- [x] 1.5 Retire broken `just env-help` alias targets and update release notes.
- [x] 1.6 Converge public onboarding, runbook, README, and script-reference surfaces on the
  canonical host env.
- [x] 1.7 Update hardening checks so they enforce the new public bootstrap truth instead of the
  retired repo-local env guidance.
- [x] 1.8 Split lightweight interpreter ensure from full host-env apply semantics across package and
  CLI surfaces.
- [x] 1.9 Replace implicit `environment.yml` dependency preload with shared lock-sync proof.
- [x] 1.10 Collapse optional IDE sync residue onto the package-owned host-env manager.
- [x] 1.11 Retire compatibility-only `scripts.env.host_env_contract`.
- [x] 1.12 Retire compatibility-only script-local host-env aliases inside `manage_host_env`.

______________________________________________________________________

## Validation

- [x] 2.1 Run `openspec validate --changes`.
- [x] 2.2 Run targeted host-env pytest coverage.
- [x] 2.3 Prove direct `python3 -m scripts.env.manage_host_env doctor ...` execution works from a
  bare interpreter with CLI/runtime imports blocked.
- [x] 2.4 Verify public environment surfaces no longer point at repo-local dev env bootstrap flows.
- [x] 2.5 Validate targeted tests proving `python --ensure` avoids replaying requirements sync.
- [x] 2.6 Validate targeted tests proving `doctor` rejects missing proof while `apply` restores
  readiness.
- [x] 2.7 Validate targeted regression coverage for optional IDE sync without script-wrapper
  fallback.
- [x] 2.8 Validate package-owner coverage for host-env contract helpers after wrapper retirement.
- [x] 2.9 Validate wrapper tests against direct package-owner host-env imports after alias
  retirement.
- [x] 2.10 Archive the change after closeout and live-spec synchronization.

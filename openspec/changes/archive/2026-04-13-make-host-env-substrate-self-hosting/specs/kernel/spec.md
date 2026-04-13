# Delta for kernel

______________________________________________________________________

## ADDED Requirements

### Requirement: Host Env Contract And Manager Are Self-Hosting

The repository kernel MUST keep the canonical host-env contract loader and manager runnable from a
bare interpreter using only the Python standard library and bootstrap-safe package owners in the
checked-out repository tree.

#### Scenario: bare interpreter can doctor the tracked host env without CLI runtime imports

- GIVEN `di_effect_tooling.cli`, `click`, `typer`, `di_effect_stdlib`, and `lazy_object_proxy`
  imports are unavailable in the active interpreter
- WHEN an operator runs `python -m scripts.env.manage_host_env doctor --repo-root <repo-root>`
- THEN the command MUST still load the tracked host-env contract and emit a deterministic status
  report
- AND the command MUST fail only on real contract/manager state, not because the shared CLI runtime
  was imported first

#### Scenario: script shell delegates to the canonical package owner

- GIVEN `di_effect_tooling.repo.env_management` is the canonical host-env behavior owner
- WHEN an operator runs `python -m scripts.env.manage_host_env apply`, `doctor`, or `python`
- THEN the script entrypoint MUST delegate host-env behavior to the package owner instead of
  reimplementing the logic locally
- AND host-env status formatting MUST come from the same canonical owner

#### Scenario: lightweight interpreter ensure does not replay full dependency sync

- GIVEN an operator runs `python -m scripts.env.manage_host_env python --ensure`
- WHEN the canonical host env already exists or only the interpreter minor version needs repair
- THEN the command MUST ensure interpreter availability and print the canonical Python path
- AND it MUST NOT replay locked requirements installation on every call
- AND full dependency convergence MUST remain explicit through `env apply`

#### Scenario: doctor validates explicit lock-sync proof instead of env-file preload

- GIVEN `environment.yml` is only the substrate env baseline
- AND locked requirements sync has not been proven for the current lock/interpreter pair
- WHEN an operator runs `python -m scripts.env.manage_host_env doctor`
- THEN the command MUST fail host-env readiness
- AND it MUST point at `env apply` as the repair surface
- AND it MUST report the shared proof artifact path used for cross-worktree readiness validation

#### Scenario: public setup surfaces no longer advertise repo-local dev env bootstrap flows

- GIVEN the tracked host env is the canonical local development baseline
- WHEN an operator follows the public onboarding, runbook, README, or justfile environment entry
  surfaces
- THEN those surfaces MUST point to `manage_host_env` and lock-first requirements installation
- AND they MUST NOT present repo-local `uv` / `pip + venv` / Poetry development setup as the
  primary path

# Design: Make Host Env Substrate Self-Hosting

______________________________________________________________________

## Context

The repository already has the right conceptual layering for host-env management:

- `env_contract.py` owns the tracked contract and baseline file parsing
- `env_management.py` owns status, validation, and mutation behavior
- `scripts.env.manage_host_env` should only be the repo-local CLI shell

The problem was implementation drift, not missing concepts:

- contract loading still depended on non-bootstrap-safe helpers
- the script shell started to duplicate the package owner
- output formatting lived in multiple places
- `justfile` still referenced removed bootstrap tokens
- public docs and runbooks still told contributors to create repo-local dev virtualenvs
- `python --ensure` still reused the full `apply` path, so a lightweight interpreter query could
  replay locked requirements installation
- `environment.yml` still preloaded `requirements-dev.txt`, so host-env readiness depended on an
  implicit side effect instead of explicit lock-sync proof

That is exactly the kind of residue that later causes more fragments such as "add `mise`",
"add `direnv`", and "keep the old alias too". The substrate needs to collapse back into one kernel
before any optional projection surface is considered.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep host-env contract loading and management runnable in a bare interpreter.
- Make the package layer the only owner for host-env logic and status formatting.
- Keep `scripts.env.manage_host_env` as a thin stdlib wrapper with compatibility flags.
- Keep `python --ensure` lightweight so interpreter-path resolution does not imply full dependency
  convergence.
- Make lock-backed dependency convergence explicit and provable across linked worktrees.
- Retire obviously broken bootstrap alias residue in `justfile`.
- Converge user-visible environment setup docs and runbooks on the canonical host env.
- Prove the bootstrap-safe boundary with targeted tests.

**Non-Goals:**

- Replace the conda-compatible host-env authority.
- Push `mise` or `direnv` into authority ownership for the host environment.
- Rewrite every repository document that happens to mention environments.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - active change artifacts under `openspec/changes/make-host-env-substrate-self-hosting/`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.env_contract` remains the canonical contract owner
  - `di_effect_tooling.repo.env_management` remains the canonical behavior owner
  - `scripts.env.manage_host_env` remains the bootstrap-safe repo-local CLI entrypoint

- Rejected parallel workflow:

  - Keep a second host-env implementation in `scripts/env/manage_host_env.py`. This was rejected
    because it recreates the exact duplication the change is supposed to remove.
  - Introduce `mise + envrc` as a second environment authority. This was rejected because the
    substrate had not yet converged on one canonical owner, so adding another layer would only hide
    the conflict instead of resolving it.

- Simplest stable owner model:

  - `kernel` already owns bootstrap safety and dependency direction for repository entrypoints.
    No new capability or new environment abstraction is required.

______________________________________________________________________

## Decisions

- Rework `di_effect_tooling.repo.env_contract` to stdlib-only TOML loading with a minimal fallback
  parser for old interpreters.
- Keep host-env behavior in `di_effect_tooling.repo.env_management` and add canonical status
  emission there so wrappers do not duplicate output formatting.
- Rewrite `scripts.env.manage_host_env` to stdlib `argparse` parsing plus delegation to package
  owners.
- Preserve compatibility-only acceptance for legacy `--config`, `--config-section`, and
  `--log-json` flags.
- Add a canonical `ensure_host_env_python` package helper and route all `python --ensure` surfaces
  through it instead of through `apply_host_env`.
- Record requirements-sync proof under a cross-worktree host-env state root keyed by the primary
  checkout identity, then make `doctor` validate that proof instead of relying on inline
  `environment.yml` dependency preload.
- Reduce `environment.yml` to the substrate env only: Python, pip, and baseline conda channels.
- Make optional IDE alignment surfaces such as `sync_pycharm_sdk` call the package-owned host-env
  manager directly instead of importing script-layer wrapper internals.
- Remove compatibility-only contract re-export shells once no tracked production caller depends on
  them.
- Remove compatibility-only script-local host-env aliases once tracked callers no longer depend on
  them.
- Replace the broken `just env-help` alias target with a supported bootstrap printer surface.
- Update onboarding/runbook/README/script-reference surfaces so the public setup path points only at
  `manage_host_env` plus lock-first requirements installation.

______________________________________________________________________

## Risks / Trade-offs

- Risk: package-level bootstrap safety now matters even more because the script shell delegates to
  it directly.
  Mitigation: add blocked-import regression coverage for the wrapper path.
- Risk: there are still broader docs that describe older `uv`-managed repo-local env flows.
  Mitigation: converge the public onboarding/runbook/README surfaces in this slice and leave only
  deeper, non-user-facing references for later cleanup.
- Risk: some callers may have been relying on script-private helpers for tests.
  Mitigation: move real behavior tests to the package owner and patch direct package-owner imports
  in wrapper tests instead of keeping compatibility aliases alive.
- Risk: operators may mistake `python --ensure` for a full environment repair command.
  Mitigation: keep `env apply` as the explicit full-convergence surface and document the lighter
  `python --ensure` semantics in runbook and changelog text.
- Risk: existing shared host envs bootstrapped before the proof change will fail `doctor` once
  until operators run `env apply`.
  Mitigation: the failure is explicit and actionable because `doctor` prints the proof path and the
  exact `env apply` repair surface.

______________________________________________________________________

## Migration Plan

- Make the contract loader self-hosting.
- Make `env_management` the canonical host-env owner including output emission.
- Collapse `scripts.env.manage_host_env` into a thin wrapper.
- Split lightweight interpreter ensure from full host-env apply semantics.
- Replace implicit `environment.yml` dependency preload with shared requirements-sync proof.
- Move logic tests to the package layer and keep wrapper tests thin.
- Retire broken `justfile` alias targets.
- Converge public environment documentation on the canonical host env.
- Validate OpenSpec artifacts, targeted pytest, and direct bare-interpreter execution.

______________________________________________________________________

## Open Questions

- Post-convergence tooling evaluation is now tracked in
  [Modern Tooling Replacement Matrix](../../../../docs/planning/ecosystem/eco-006-modern-tooling-replacement-matrix.md).
  Current recommendation: `mise` remains optional projection only, `.envrc` remains subordinate,
  and `pixi` is the only serious authority-replacement candidate.

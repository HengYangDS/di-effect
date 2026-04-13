# Design: Retire Bootstrap Env Residue

______________________________________________________________________

## Context

The repository already finished the important convergence step elsewhere:

- tracked local environment authority lives in the host-env contract and its package owner
- `scripts.env.manage_host_env` is the canonical thin shell
- public onboarding and runbook surfaces already point to the canonical host env
- `bootstrap_env.py` no longer owns any tracked production path

At that point, keeping `bootstrap_env.py` alive no longer solves a real problem. It keeps alive an
older worldview where contributors may bootstrap through multiple competing recipe families.

That is not merely redundant. It recreates a shadow kernel.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Remove the retired bootstrap recipe-printer entrypoint and its direct tests.
- Converge active OpenSpec, changelog, and planning surfaces on the singular host-env story.
- Remove lint-baseline residue tied to deleted files.

**Non-Goals:**

- Replace the canonical host env with `pixi`.
- Redesign `manage_host_env.py` or `install_requirements.py`.
- Rewrite historical archives that mention older bootstrap thinking.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - active change artifacts under `openspec/changes/retire-bootstrap-env-residue/`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.env_management` remains the canonical host-env owner
  - `scripts.env.manage_host_env` remains the canonical bootstrap-safe shell

- Rejected parallel workflow:

  - Keep `bootstrap_env.py` as a hidden compatibility alias. This was rejected because a live alias
    would continue to preserve a second bootstrap narrative and drift back into public use.

- Simplest stable owner model:

  - `kernel` already owns local environment bootstrap semantics, so the correct simplification is to
    remove the parallel surface instead of preserving it.

______________________________________________________________________

## Decisions

- Delete `scripts/env/bootstrap_env.py` and `tests/unit/scripts/test_bootstrap_env.py`.
- Rename the active OpenSpec change so it records retirement rather than preservation.
- Remove the deleted files from the ruff strict baseline.
- Replace the unreleased changelog note about bootstrap self-hosting with a removal note.
- Update planning documents so the remaining open decision is `pixi` versus the current host-env
  substrate, not whether `bootstrap_env.py` should continue to exist.

______________________________________________________________________

## Risks / Trade-offs

- Risk: some untracked local automation may still call the retired entrypoint.
  Mitigation: keep the canonical replacements explicit in changelog and planning docs, and reject
  reintroduction of the retired surface.
- Risk: old active OpenSpec wording could continue to claim `bootstrap_env.py` is canonical.
  Mitigation: rename and rewrite the active change in the same slice as the code deletion.

______________________________________________________________________

## Migration Plan

- Delete the retired entrypoint and its direct tests.
- Rewrite the active OpenSpec change to express retirement.
- Remove release-note and lint-baseline residue tied to the deleted files.
- Validate OpenSpec artifacts, targeted pytest coverage on the surviving env surfaces, and codebase
  search for remaining live references.

______________________________________________________________________

## Open Questions

- Whether `pixi` should later replace the current host-env substrate. That follow-up is tracked in
  [Modern Tooling Replacement Matrix](../../../../docs/planning/ecosystem/eco-006-modern-tooling-replacement-matrix.md).

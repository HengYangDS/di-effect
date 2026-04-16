# Design: GitLab CI Convergence

---

## Context

The failing slice is not one isolated GitLab YAML typo. It spans proof-lane selection,
requirements bootstrap, direct script runtime loading, and a skill-discovery fallback that only
fails under the repo's `run_tests` temp-root layout. The fix therefore crosses hosted CI, local
hook mirrors, package compatibility surfaces, and script entrypoint bootstrap behavior.

---

## Goals / Non-Goals

**Goals:**

- make the hosted GitLab and local fast CI lanes exercise the same supported Python/runtime slice
- remove bootstrap failures caused by incomplete dev dependency selection
- keep direct script entrypoints package-owned while still runnable through `python scripts/...`
- stop non-checkout temp roots from resolving sibling worktree report artifacts

**Non-Goals:**

- introduce a parallel CI workflow outside the tracked GitLab and local mirror surfaces
- broaden supported Python minors below 3.10
- move business logic back out of `di_effect_tooling.repo` into script-private implementations

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, and active delta specs under
    `openspec/changes/gitlab-ci-convergence/`

- Repo-local extensions retained:

  - GitLab CI templates, hook mirrors, and runtime bootstrap helpers remain the repo-local proof
    and execution surfaces that implement the capability deltas

- Rejected parallel workflow:

  - a separate one-off CI recovery path was rejected because it would let local and hosted proof
    lanes drift again instead of converging on one maintained slice

---

## Decisions

- Decision: keep hosted and local matrices aligned to the tracked Python 3.6-3.13 compatibility
  contract because the repository already governs runtime support across that full window.
- Decision: use `requirements-dev.txt` as the authoritative CI install source because the tracked
  dev lockfile currently omits required direct packages for this slice.
- Decision: in hosted CI, diff-aware MCP smoke only escalates provider-specific services when the
  corresponding provider runtime env is explicitly configured; template localhost samples are not
  treated as hosted runtime authority.
- Decision: restore universal-gate default enforcement in the pre-push mirror so local proof keeps
  the same semantic gate expectation as the hosted lane.
- Decision: keep direct-entrypoint fixes in small runtime-bootstrap helpers that only expose tracked
  repo and package paths; package-owned runtime logic stays canonical.
- Decision: scope the skill-discovery fix in `skill_discovery.resolution` rather than changing the
  broader `_chronicle_runtime_*` family, because the regression is specifically about discovery
  roots that are not actual checkouts.

---

## Risks / Trade-offs

- Risk: preferring `requirements-dev.txt` over the lockfile can reduce pin strictness.
  Mitigation: limit the change to the CI bootstrap slice and keep the direct package declarations in
  tracked package metadata.
- Risk: helper bootstrap modules can become another residue surface.
  Mitigation: keep them path-only, private, and reusable across the touched script families.
- Risk: restoring the full compatibility matrix increases hosted proof time and can expose latent
  older-runtime regressions.
  Mitigation: keep the fast-lane scope and local emulator surfaces aligned with the same tracked
  contract so failures stay reproducible and are fixed instead of hidden.

---

## Migration Plan

- land the CI matrix, dependency, and direct-entrypoint bootstrap fixes together
- validate targeted script entrypoints, unit regressions, and the fast local proof lane
- push `dev` and verify the hosted GitLab jobs for the updated head instead of relying on stale
  failing pipelines

---

## Open Questions

- the tracked dev lockfile still needs a separate follow-up if the repo wants lock-first hosted
  installs again without losing required direct dependencies

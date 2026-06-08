# Design: Dependency And Tooling Latest Stable Refresh For Python 3.12+

---

## Context

The repository has one Python 3.12+ runtime epoch and several projection surfaces derived from
package metadata: generated requirements, lockfiles, CI installs, host-env bootstrap, pre-commit
hook revisions, npm lockfiles, and container image tags. Some optional dependency lanes are
compatibility resolvers, not production-admission authorities.

---

## Goals / Non-Goals

**Goals:**

- Refresh directly managed versions to latest stable releases compatible with Python 3.12+.
- Regenerate projections from existing command-plane authorities instead of editing generated files
  by hand.
- Keep concrete resolver exceptions documented and minimal.
- Prove the final state through local closeout and remote CI on `dev` and `master`.

**Non-Goals:**

- Introduce a new dependency-management workflow.
- Publish submit branches or remote task branches.
- Convert optional resolver lanes into production framework admission.
- Broaden the Python runtime floor beyond 3.12+.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - `di-effect repo requirements dev`
  - `di-effect repo requirements optional-groups`
  - `uv pip compile --python 3.12 --universal --no-strip-markers`
  - `pre-commit autoupdate`
  - `npm update --package-lock-only`
  - `di-effect repo task-branch closeout`

- Rejected parallel workflow:

  - A submit-branch route is rejected because this task uses maintainer privileges and requires
    direct remote CI verification for `dev` and `master`.

---

## Decisions

- Use `pyproject.toml` and package-local `pyproject.toml` files as dependency authorities;
  regenerate
  `requirements*.txt` and lockfiles after authority edits.
- Use resolver output as the tie-breaker for compatibility caps. A cap may remain only when the
  upgraded resolver proves an upstream dependency constraint still blocks the latest release.
- Use pre-commit's tagged autoupdate path, not bleeding-edge hook SHAs.
- Use npm package-lock refresh for LikeC4 tooling and keep the existing Node engine policy unless
  the upgraded dependency requires a stricter stable runtime.
- Treat Docker and CI image tags as runtime readiness inputs; update stable tags that can be
  verified without changing service topology.
- Keep fixes for new tool findings limited to direct blockers from the upgraded tooling.

## Recorded Exceptions

- Optional pydantic resolver lanes keep `packaging>=25,<26`; the upgraded optional lane locks still
  resolve `packaging==25.0` for governance/DataHub and related ecosystem compatibility.
- The data engineering optional lane keeps `dask[distributed]==2023.7.1`; the upgraded resolver
  still routes `soda-core-pandas-dask` through `dask-sql==2023.8.0` and the matching Dask lane.
- The DataHub quickstart image set keeps `DATAHUB_VERSION=v1.2.0.1`; the env authority documents it
  as the latest fully pullable semver quickstart set, while current upstream image tags are
  quickstart or SHA channels rather than complete matching semver auxiliary images.
- Full `pre-commit autoupdate` attempts to select `gitleaks v8.30.0`; the repository keeps
  `v8.30.1` because that higher stable tag exists and matches the CI helper tool version.

---

## Risks / Trade-offs

- Latest packages can introduce stricter type or lint behavior: run focused gates first, then the
  repository pre-push path before maintainer push.
- Optional ecosystem profiles can conflict: keep profile lockfiles isolated and retain explicit caps
  when the profile resolver proves they are still required.
- Container latest tags may not preserve service behavior: prefer stable version tags over `latest`
  and avoid topology changes.

---

## Migration Plan

- Inventory direct version authorities and generated projections.
- Upgrade Python dependencies and regenerate requirements and lockfiles.
- Upgrade pre-commit hooks, npm locks, CI templates, and container image tags where stable.
- Run local validation, archive the OpenSpec change, commit the task branch, and close out locally.
- Push `dev` and `master` by maintainer route and verify remote CI for the final SHA.

---

## Open Questions

- None.

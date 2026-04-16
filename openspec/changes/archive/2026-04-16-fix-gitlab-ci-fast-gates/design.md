# Design: Fix GitLab CI fast gates

---

## Overview

This change restores one stable fast-gate contract across hosted GitLab CI, the local
`gitlab-ci-local` emulator, and the repo governance checks that run inside that lane.

---

## Architecture

1. Route hosted and local GitLab fast validation through the same canonical entrypoint:
   `python -m scripts.run.run_ci_pipeline --mode fast`.
1. Make validator selection environment-resilient so `auto` does not choose `glab` when
   `GITLAB_HOST` or repo remote state makes that backend unusable.
1. Preserve linked-worktree semantics inside the Docker gate by forcing the local GitLab
   emulator onto the shell executor and mounting the primary checkout root.
1. Treat `.gitlab-ci-local/` as local runtime state rather than canonical repo content so
   policy scanners do not read transient build copies as governed source files.

---

## Implementation Details

- `.config/ci/gitlab-ci.local.yml` now bootstraps the same Python tooling needed by the
  fast gate and invokes `scripts.run.run_ci_pipeline --mode fast` directly.
- `scripts.run.run_gitlab_ci_local` defaults to shell executor mode inside the Docker gate
  and removes stale `.gitlab-ci-local/builds` residue before and after emulator runs.
- The worktree Docker override mounts the full primary checkout root so branch/dirty-state
  checks inside the gate see the same Git metadata contract as the host.
- Repo path scanning now skips `.gitlab-ci-local` by default, and resource-script checks
  explicitly exclude that transient runtime root.
- Governance artifacts and ontology projections are regenerated as part of convergence so
  the fast gate observes current repo state instead of stale derived files.

---

## Tradeoffs

- Shell executor mode is less isolated than a pure Docker executor job, but it is the only
  mode that preserves the linked-worktree Git contract required by this repository.
- Skipping `.gitlab-ci-local` in repo scans narrows scanner visibility, but that surface is
  documented local helper state and not repository truth.

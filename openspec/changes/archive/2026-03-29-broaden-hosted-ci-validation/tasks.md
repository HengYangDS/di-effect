# Tasks: Broaden hosted CI validation

______________________________________________________________________

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm local CI still treated hosted validation as a GitLab-only stage even though
  the repo already governed GitHub and GitLab hosted CI together.
- [x] 0.2 Route the change to `proof-lane-execution` while preserving GitLab helper reuse and
  legacy skip compatibility.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a shared hosted-CI validator entrypoint for GitHub and GitLab definitions.
- [x] 1.2 Keep GitLab validation as a focused leaf helper and align its CLI entrypoint with
  the standard config-aware Typer contract.
- [x] 1.3 Promote the local CI stage and skip option naming from GitLab-only to hosted-CI
  terminology while preserving the legacy alias.
- [x] 1.4 Reuse one canonical external quality tool catalog for hosted-CI-adjacent advisory
  audits and quality inventory reporting, with `glab` as the primary GitLab hosted validator
  and `gitlab-ci-local` retained only as a local fallback.
- [x] 1.5 Preserve direct `python scripts/...` execution for hosted-CI-adjacent entrypoints
  that import repo-local `scripts.*` modules.

______________________________________________________________________

## Validation

- [x] 2.1 Add regression coverage for hosted provider selection and local CI stage wiring.
- [x] 2.2 Run targeted `pytest --no-cov` for the updated hosted-CI, GitLab, and local-CI
  tests.
- [x] 2.3 Run targeted `ruff check` for the touched validator, pipeline, and test files.
- [x] 2.4 Add regression coverage for external quality inventory/advisory catalog reuse and
  direct script entrypoint bootstrap execution.

______________________________________________________________________

## Closeout

- [x] 3.1 Validate the active OpenSpec change and push the change to `origin/dev`.

# Design: Bootstrap pipeline-spec CI runtime

## Context

This follow-up only closes runtime bootstrap gaps that surfaced during hosted proof-lane
convergence:

- hosted `gitleaks` and `precommit` jobs invoke `python -m pre_commit`
- `scripts/checks/check_pipeline_specs.py` is expected to bootstrap repository imports for direct
  execution

The change must stay cross-platform. Project-owned scripts remain Python-based, while the GitLab
template keeps Linux-specific shell only inside the hosted Linux runner surface.

---

## Decisions

### Install `pre-commit` explicitly in hook-backed hosted jobs

The hosted jobs now install `pre-commit` immediately before invoking `python -m pre_commit`.

Why:

- it removes reliance on transitive availability from broader dev dependency sets
- it keeps the runtime requirement local to the jobs that need it
- it works uniformly across GitHub-hosted runners and GitLab Linux images without introducing a
  Windows-only or macOS-only script path

### Defer reporting-helper imports until after bootstrap

`check_pipeline_specs.py` now imports repo-local reporting helpers inside `_run()` after
`_bootstrap()` executes.

Why:

- direct file-path module loading no longer fails before repository Python paths are seeded
- the change is minimal and does not alter validation behavior or reporting semantics

---

## Rejected Alternatives

- Add `pre-commit` permanently to every shared bootstrap path: rejected because only two hosted jobs
  need the command and wider installation increases CI churn.
- Wrap `check_pipeline_specs.py` in a shell launcher: rejected because it would move a Python import
  ordering problem into another execution surface without fixing the module itself.

---

## Validation Plan

- sync generated GitHub and GitLab CI files from the tracked templates
- run targeted unit coverage for `check_pipeline_specs` and CI-template consistency without the
  repository-wide coverage gate
- run `check_openspec_change_completeness` to verify the active change layout

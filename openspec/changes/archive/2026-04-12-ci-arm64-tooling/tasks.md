# Tasks: Converge CI arm64 tooling

______________________________________________________________________

## Status

- State: archived
- Progress: 19/19 completed
- Last Updated: 2026-04-12

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays limited to current-`dev` hosted arm64 CI convergence.
- [x] 0.2 Route the normative behavior to `proof-lane-execution` and keep generated metadata as a
  derived impact.
- [x] 0.3 Record the clean-runner bootstrap and empty-state artifact decisions in `design.md`.

______________________________________________________________________

## Implementation

- [x] 1.1 Stabilize hosted GitLab arm64 Taplo and repo-local tool-bin bootstrap in the tracked CI
  surfaces.
- [x] 1.2 Refresh the tracked runbook registry and DocOS metadata surfaces required by the repaired
  proof entrypoints.
- [x] 1.3 Make repo ontology policy proof treat the missing default runtime artifact as empty-state
  only when no source runtime snapshot exists.
- [x] 1.4 Make handoff recovery policy proof treat the missing default contract as empty-state only
  when no handoff batches exist, and keep targeted regression coverage.
- [x] 1.5 Make hosted Mermaid render proof use an arm64-safe browser bootstrap plus root-safe
  Puppeteer flags in CI containers.
- [x] 1.6 Route Python 3.6-sensitive policy date parsing through the shared compat ISO-date
  helpers so compat jobs do not fail on `date.fromisoformat`.
- [x] 1.7 Publish explicit host-env contract helper names so Python 3.6 script imports do not rely
  on module-level `__getattr__`.
- [x] 1.8 Make `tests/unit/scripts` an explicit package so Python 3.6 pytest collection can import
  shared script-test support modules.
- [x] 1.9 Publish explicit `di_effect_tooling.repo.policy` helper names so Python 3.6 policy tests do not rely
  on module-level `__getattr__`.
- [x] 1.10 Replace Python 3.7-only subprocess helper keywords in the pre-commit hook regression test
  path.
- [x] 1.11 Load script-test support modules by file path so `pytest` importlib + xdist collection
  on Python 3.6 cannot bind against unrelated top-level `tests` packages.
- [x] 1.12 Scope hosted CI validation and `actionlint` bootstrap by provider so GitLab-only diffs
  on arm64 runners without GitHub egress can still complete policy validation.
- [x] 1.13 Backfill Python 3.6/3.7-safe host detection, polling, closeout, and dataclass-aware
  regression coverage so the repaired arm64 tooling lane stays green across compat jobs.

______________________________________________________________________

## Validation

- [x] 2.1 Run OpenSpec validation and targeted local regression checks for the repaired proof-lane
  behavior, including the dirty-worktree handoff/task-closeout docstring policy closure.
- [x] 2.2 Re-run hosted `dev` and `master` pipelines and confirm the policy lane closes with the
  active change in place.

______________________________________________________________________

## Closeout

- [x] 3.1 Integrate the active OpenSpec change into `dev`, fast-forward `master`, and archive the
  change after proof-lane closure is complete.

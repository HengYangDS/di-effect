# Tasks: Optimize proof-lane file-scan runtime

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Profile the current proof-lane hotspots and identify concrete repeated I/O patterns.
- [x] 0.2 Route the change through `proof-lane-execution` instead of inventing a parallel runtime
  optimization surface.
- [x] 0.3 Record the final helper ownership and CLI-boundary decisions in `design.md` after the
  first implementation tranche lands.

______________________________________________________________________

## Implementation

- [x] 1.1 Refactor `check_config_layout.py` to reuse one prepared Python-source inventory for
  runtime-env and governed artifact literal checks.
- [x] 1.2 Refactor section-governance target resolution to reuse one normalized candidate inventory
  and keep the CLI entrypoint thin.
- [x] 1.3 Refactor OpenSpec archive cleanup planning to reuse one archive snapshot across migration,
  task, reference, redirect, and rename planning.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit coverage for config-layout, section-governance, and archive-planning
  surfaces touched by the change.
- [x] 2.2 Re-profile the targeted proof commands and confirm file-read / path-resolution counts drop
  without changing findings.
- [x] 2.3 Run targeted proof commands from the changed surfaces and record the retained results.

______________________________________________________________________

## Closeout

- [x] 3.1 Validate the active OpenSpec change set and push the branch once the measured runtime
  improvements and proof coverage are both confirmed.

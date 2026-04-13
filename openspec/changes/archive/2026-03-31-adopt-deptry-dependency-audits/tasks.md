# Tasks: Adopt deptry-backed dependency audits for governed packages

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm `deptry` is the highest-match mature backend for package dependency hygiene in
  this monorepo, and keep `semgrep`/`jscpd` out of this increment.

______________________________________________________________________

## Implementation

- [x] 1.1 Add tracked deptry policy, loader, and gate-policy constants for canonical repo use.
- [x] 1.2 Implement `run_deptry` with changed-only package selection, per-package waivers, and
  repo-native failure rendering.
- [x] 1.3 Wire deptry into pre-commit, policy execution, quality inventory evidence, and principle
  backend classification.
- [x] 1.4 Normalize validated direct dependency drift uncovered by adoption and retire the deptry
  tool-first exception.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted deptry policy/runner/inventory/unit suites plus affected policy-step and
  config-layout tests.
- [x] 2.2 Re-run blocking generators and policy checks after generated governance/reporting
  surfaces are refreshed.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge and synchronize any promoted live specs.

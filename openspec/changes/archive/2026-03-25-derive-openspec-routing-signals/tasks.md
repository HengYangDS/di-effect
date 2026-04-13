# Tasks: Derive OpenSpec Routing Signals

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-25

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and the official-vs-local boundary.

______________________________________________________________________

## Implementation

- [x] 1.1 Extract shared proposal-routing parsing helpers under `di_effect_tooling.repo` and update existing completeness checks to reuse them.
- [x] 1.2 Implement derived OpenSpec routing-signal aggregation from live taxonomy plus active or archived proposal metadata.
- [x] 1.3 Publish canonical routing-signal artifact defaults under the existing OpenSpec artifact root.
- [x] 1.4 Add a repository script that generates the routing-signal report without creating a second tracked truth surface.
- [x] 1.5 Wire the routing-signal surface into existing policy or OpenSpec probe flows.
- [x] 1.6 Update focused workflow docs to describe routing signals as advisory evidence for split or merge decisions.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted OpenSpec validation, repo-local checks, and focused unit tests.
- [x] 2.2 Update task status and evidence after verification.

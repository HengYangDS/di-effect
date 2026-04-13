# Tasks: Retire semantic compatibility shims

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-27

______________________________________________________________________

## Completed Work

______________________________________________________________________

## 1. Change Preparation

- [x] 1.1 Record the remaining semantic compatibility shims and affected live capabilities.
- [x] 1.2 Add proposal, design, and delta spec scaffolding.

______________________________________________________________________

## 2. Implementation

- [x] 2.1 Bind compatibility-surface policy rows to an active OpenSpec `change_slug`.
- [x] 2.2 Extend semantic identifier review policy loading, validation, and tests for active change linkage.
- [x] 2.3 Document the strengthened compatibility-surface contract in operator-facing script guidance.
- [x] 2.4 Reuse the public import contract gate to block deprecated compatibility imports outside the semantic allowlist.

______________________________________________________________________

## 3. Verification

- [x] 3.1 Run OpenSpec completeness plus semantic naming/policy validation lanes.

______________________________________________________________________

## 4. Shim Retirement

- [x] 4.1 Remove `di_effect_dataeng.csv_utils` after downstream imports finish migrating to `di_effect_dataeng.csv_io`.
- [x] 4.2 Remove `di_effect_perf.async_utils` after downstream imports finish migrating to `di_effect_perf.loop_resources`.

______________________________________________________________________

## 5. Closeout

- [x] 5.1 Delete the two compatibility-surface policy rows and archive this change after both shims are removed.

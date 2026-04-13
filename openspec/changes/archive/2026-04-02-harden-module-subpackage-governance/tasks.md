# Tasks: Harden Module Subpackage Governance

______________________________________________________________________

## Status

- State: archived
- Progress: 23/23 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for namespace ownership, proof ratchet scope, and boundary-only
  package roots.

______________________________________________________________________

## Implementation

- [x] 1.1 Migrate `repo_ontology` from sibling prefix files to an owned `repo_ontology/`
  subpackage with `api.py` and boundary-only `__init__.py`.
- [x] 1.2 Add reusable namespace-family detection helpers for governed module-layout enforcement.
- [x] 1.3 Harden `check_module_layout` so changed-only and explicit-target scans expand touched
  namespace families and emit one family-level failure.
- [x] 1.4 Add unit coverage for namespace-family detection and module-layout integration behavior.
- [x] 1.5 Replace conflicting guideline text with the singular namespace-ownership rule.
- [x] 1.6 Migrate `section_governance` from sibling prefix files to an owned `section_governance/`
  subpackage and update the affected execution surfaces.
- [x] 1.7 Migrate `quality_tool_inventory` from sibling prefix files to an owned
  `quality_tool_inventory/` subpackage and update the affected generator/test surfaces.
- [x] 1.8 Migrate `skill_discovery` from sibling prefix files to an owned `skill_discovery/`
  subpackage and update the affected maintenance/runtime surfaces.
- [x] 1.9 Migrate `openspec_changed` from sibling prefix files to an owned `openspec_changed/`
  subpackage and update the affected spec-delta aggregation surfaces.
- [x] 1.10 Migrate `openspec_spec` from sibling prefix files to an owned `openspec_spec/`
  subpackage and update the affected spec-validation surfaces.
- [x] 1.11 Migrate `openspec_change` from sibling prefix files to an owned `openspec_change/`
  subpackage and update the affected OpenSpec change-surface and routing surfaces.
- [x] 1.12 Migrate `governance_kernel` from sibling prefix files to an owned
  `governance_kernel/` subpackage and update the affected bootstrap, generator, and observe-mode
  surfaces.
- [x] 1.13 Migrate `tool_stack` from sibling prefix files to an owned `tool_stack/` subpackage
  and update the affected runtime, drift-check, and CLI surfaces.
- [x] 1.14 Migrate `branch_promotion` from sibling prefix files to an owned
  `branch_promotion/` subpackage and update the affected hook, check, and branch-runtime surfaces.
- [x] 1.15 Migrate shared git-hook `_hook*` helpers from sibling prefix files to an owned
  `_hook/` subpackage and update the affected hook entrypoints, impact mapping, and mirrored tests.
- [x] 1.16 Migrate hook-local `_pre_commit*` and `_pre_push*` helper families from sibling prefix
  files to owned `_pre_commit/` and `_pre_push/` subpackages and update the affected hook
  entrypoints, hardening guards, impact mapping, and mirrored tests.

______________________________________________________________________

## Spec Sync

- [x] 2.1 Add active delta specs for `package-isolation` and `proof-baseline`.
- [x] 2.2 Synchronize the live capability specs with the new namespace-ownership and proof-ratchet
  requirements.

______________________________________________________________________

## Validation

- [x] 3.1 Run targeted lint, unit tests, and policy validation for the migrated package and new
  module-layout rule.

______________________________________________________________________

## Closeout

- [x] 4.1 Archive the change after integration and lifecycle closeout.

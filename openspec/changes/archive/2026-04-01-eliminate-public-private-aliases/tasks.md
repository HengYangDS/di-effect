# Tasks: Eliminate public/private alias shims

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Inventoried and removed repo-wide same-name `public = _public` shims from governed Python files.
- Renamed canonical shared helpers so public names are defined directly instead of being re-exposed from private spellings.
- Converted compatibility-oriented maintenance surfaces to bounded explicit legacy routing instead of same-name alias shells.
- Added an AST-backed `check_public_private_alias_shims` proof gate and wired it into policy execution and pre-commit.
- Extended the alias-shim proof gate to fail `public = _private_module.public_symbol` exports and removed the remaining governed stock of that pattern.
- Removed repo-wide public-source/private-local import aliases such as `from pkg import helper as _helper` and updated affected tests to follow the new non-private naming surface.
- Removed remaining direct top-level name-assignment shims such as `exported = _impl` and `_scan_roots = SCAN_ROOTS` from governed Python sources.
- Removed remaining private-import-as-public alias variants from touched tests and corrected one stale `check_doc_depth` assertion in the same touched test surface so the file validates cleanly.
- Removed attr-rooted fake-private local shim clusters from policy orchestration modules such as `step_catalog`, `step_builder`, `step_catalog_docs`, `work_tracking_commands`, and the constant layer in `run_policy`.
- Updated `run_policy` tests to assert and patch the real `policy_constants` namespace instead of local underscore rebinding shells.
- Removed unconsumed attr-rooted helper alias stock from `run_matrix_tests` and direct conda-helper rebinding from `run_mypy`, updating the affected matrix logging test to patch the real helper namespace.
- Removed attr-rooted helper alias stock from `autonomous_evolve` and Temporal runtime/schedule defaults, moving affected tests to the real helper or domain namespaces instead of local underscore rebinding shells.
- Removed attr-rooted alias stock from `discover_refactor_opportunities`, `generate_quality_tool_inventory`, and `di_effect_core.injector.asyncio`, moving affected tests to `profile_signals`, `quality_tool_inventory_sources`, and `async_resolver`.
- Removed attr-rooted alias stock from Docker shadow materialization/state helpers, rewiring runtime/host/shared callers and affected tests directly to `docker_shadow_state` and `docker_shadow_transfer`.
- Removed attr-rooted fake-private helper rebinding from `discover_skill_opportunities`, rewiring the script and affected tests directly to `skill_opportunity_runtime` for the runtime-owned private surface.
- Removed the final attr-rooted fake-private helper stock from `run_policy`, rewiring production calls and affected tests to the real `policy_change_flags`, `policy_shared`, `policy_changes`, `policy_modes`, `policy_execution`, and `policy_listing` owner namespaces.
- Reduced the attr-rooted fake-private alias inventory to zero before promoting that category into the canonical proof gate.
- Promoted the former attr-rooted fake-private inventory scan into the repo-local AST proof gate so commits and policy lanes now fail `private local <- public-root attribute` shims directly.
- Validated the cleanup with targeted Ruff, pytest, repo-local alias-shim enforcement, `check_spec_deltas`, and `openspec validate --changes`.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Inventory the repo-wide alias-shim anti-pattern and confirm the real scope includes equivalent import-alias variants.
- [x] 0.2 Route the invariant to `proof-baseline` and keep the authority repo-local instead of remote-review-first.

______________________________________________________________________

## Implementation

- [x] 1.1 Remove same-name `public = _public` shims from governed Python sources.
- [x] 1.2 Remove equivalent top-level private-import alias variants that disguise `_private` names as public local names.
- [x] 1.2b Remove equivalent top-level public-import alias variants that disguise public names as fake-private local names.
- [x] 1.2c Remove equivalent top-level direct assignment aliases that disguise `_private` names as public local names or disguise public names as fake-private local names.
- [x] 1.3 Add and wire one AST-backed repo-local checker for assignment and import alias shims.

______________________________________________________________________

## Validation

- [x] 2.1 Add targeted regression coverage for the checker, policy wiring, and touched cleanup surfaces.
- [x] 2.2 Run targeted lint, pytest, repo-local checker, and OpenSpec validation for the change.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after validation passes and the cleanup is integrated through the local-first workflow.

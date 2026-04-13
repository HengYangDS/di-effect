# Proposal: Eliminate public/private alias shims

______________________________________________________________________

## Why

The repository already claims strong SSOT, DRY, and public/private boundary discipline, but a repo-wide naming anti-pattern still slipped through:

- canonical shared names were implemented as private symbols and then re-exposed with `public = _public`
- private modules or helpers were imported as public local names such as `from pkg import _helper as helper`
- public modules or helpers were imported as fake-private local names such as `from pkg import helper as _helper`
- public names were also rebound from private module handles such as `symbol = _module.symbol`
- public names were rebound from private names with non-matching spellings such as `exported = _impl`
- private local names were rebound from public names such as `_scan_roots = SCAN_ROOTS`

That structure is not harmless style noise. It creates two names for one semantic role, weakens grepability and review clarity, and lies about boundary intent. If a symbol is canonical enough to be shared under a public name, the definition site should carry that canonical name directly.

This cleanup is intentionally local-first. The repository should fail these violations inside task worktrees, pre-commit, and policy execution before any remote PR workflow becomes relevant.

______________________________________________________________________

## What Changes

In scope:

- remove repo-wide same-name `public = _public` shims from governed Python sources
- remove equivalent top-level import-alias variants that disguise `_private` names as public local names or disguise public names as fake-private local names
- remove equivalent top-level assignment-alias variants that disguise `_private` names as public local names or disguise public names as fake-private local names
- remove top-level `public = _private_module.public_symbol` export aliases from governed Python sources
- remove high-churn private local shims rebound from public namespace attributes in policy orchestration modules when the underscore spelling is not semantically private
- rename canonical shared helpers so their definition sites use the real public names directly
- keep compat façades compliant with dependency-hygiene policy by using explicit dynamic export loading instead of static third-party import aliases
- keep bounded compatibility handling explicit where needed instead of using silent alias shells
- add one AST-backed proof gate for these patterns and wire it into repo-local policy and pre-commit execution
- add targeted regression coverage and an OpenSpec delta for the new invariant

Out of scope:

- eliminating every cross-module private access pattern in the repository
- renaming intentionally private symbols that remain private and are not disguised as public
- introducing remote-only governance or vendor-specific lint backends as the enforcement authority

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=repo-local proof gates MUST fail Python sources that disguise private implementations through top-level public/private assignment shims, public aliases of private imports, private local aliases of public imports, private local aliases of public-root attributes, or public aliases of private module-handle attributes, while keeping dunder-module imports out of scope for this rule; facet:lifecycle=validation; facet:surface=cli,schema; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`packages/di-effect-cli/src/di_effect_cli/cli.py`](../../../../packages/di-effect-cli/src/di_effect_cli/cli.py)
  - [`packages/di-effect-compat/src/di_effect_compat/cachetools.py`](../../../../packages/di-effect-compat/src/di_effect_compat/cachetools.py)
  - [`packages/di-effect-compat/src/di_effect_compat/lazy_object_proxy.py`](../../../../packages/di-effect-compat/src/di_effect_compat/lazy_object_proxy.py)
  - [`packages/di-effect-compat/src/di_effect_compat/packaging.py`](../../../../packages/di-effect-compat/src/di_effect_compat/packaging.py)
  - [`packages/di-effect-compat/src/di_effect_compat/pluggy.py`](../../../../packages/di-effect-compat/src/di_effect_compat/pluggy.py)
  - [`packages/di-effect-compat/src/di_effect_compat/pydantic.py`](../../../../packages/di-effect-compat/src/di_effect_compat/pydantic.py)
  - [`packages/di-effect-compat/src/di_effect_compat/tenacity.py`](../../../../packages/di-effect-compat/src/di_effect_compat/tenacity.py)
  - [`packages/di-effect-core/src/di_effect_core/graph/_shared.py`](../../../../packages/di-effect-core/src/di_effect_core/graph/_shared.py)
  - [`packages/di-effect-core/src/di_effect_core/graph/core.py`](../../../../packages/di-effect-core/src/di_effect_core/graph/core.py)
  - [`packages/di-effect-core/src/di_effect_core/injector/asyncio.py`](../../../../packages/di-effect-core/src/di_effect_core/injector/asyncio.py)
  - [`packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py`](../../../../packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py)
  - [`packages/di-effect-data/src/di_effect_data/pipeline/spec/normalization.py`](../../../../packages/di-effect-data/src/di_effect_data/pipeline/spec/normalization.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/cli/check_reporting.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/cli/check_reporting.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/docs/paths.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/docs/paths.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py)
  - [`scripts/checks/check_public_private_alias_shims.py`](../../../../scripts/checks/check_public_private_alias_shims.py)
  - [`scripts/checks/check_package_init_boundaries.py`](../../../../scripts/checks/check_package_init_boundaries.py)
  - [`scripts/generate/generate_completions.py`](../../../../scripts/generate/generate_completions.py)
  - [`scripts/maintenance/refactor_ssot_signals.py`](../../../../scripts/maintenance/refactor_ssot_signals.py)
  - [`scripts/maintenance/refactor_structural_signals.py`](../../../../scripts/maintenance/refactor_structural_signals.py)
  - [`scripts/maintenance/autonomous_evolve.py`](../../../../scripts/maintenance/autonomous_evolve.py)
  - [`scripts/maintenance/discover_refactor_opportunities.py`](../../../../scripts/maintenance/discover_refactor_opportunities.py)
  - [`scripts/maintenance/manage_temporal_runtime.py`](../../../../scripts/maintenance/manage_temporal_runtime.py)
  - [`scripts/maintenance/manage_temporal_schedules.py`](../../../../scripts/maintenance/manage_temporal_schedules.py)
  - [`scripts/generate/generate_quality_tool_inventory.py`](../../../../scripts/generate/generate_quality_tool_inventory.py)
  - [`scripts/maintenance/discover_skill_opportunities.py`](../../../../scripts/maintenance/discover_skill_opportunities.py)
  - [`scripts/run/docker_shadow_exec_host.py`](../../../../scripts/run/docker_shadow_exec_host.py)
  - [`scripts/run/docker_shadow_exec_runtime.py`](../../../../scripts/run/docker_shadow_exec_runtime.py)
  - [`scripts/run/docker_shadow_exec_shared.py`](../../../../scripts/run/docker_shadow_exec_shared.py)
  - [`scripts/run/docker_shadow_materialization.py`](../../../../scripts/run/docker_shadow_materialization.py)
  - [`scripts/run/policy/step_builder.py`](../../../../scripts/run/policy/step_builder.py)
  - [`scripts/run/policy/step_catalog.py`](../../../../scripts/run/policy/step_catalog.py)
  - [`scripts/run/policy/step_catalog_docs.py`](../../../../scripts/run/policy/step_catalog_docs.py)
  - [`scripts/run/policy/work_tracking_commands.py`](../../../../scripts/run/policy/work_tracking_commands.py)
  - [`scripts/run/run_matrix_tests.py`](../../../../scripts/run/run_matrix_tests.py)
  - [`scripts/run/run_mypy.py`](../../../../scripts/run/run_mypy.py)
  - [`scripts/run/run_policy.py`](../../../../scripts/run/run_policy.py)
  - [`.pre-commit-config.yaml`](../../../../.pre-commit-config.yaml)
  - [`.pre-commit-fast.yaml`](../../../../.pre-commit-fast.yaml)
  - [`tests/unit/scripts/test_check_public_private_alias_shims.py`](../../../../tests/unit/scripts/test_check_public_private_alias_shims.py)
  - [`tests/unit/di_effect_cli/test_run_policy.py`](../../../../tests/unit/di_effect_cli/test_run_policy.py)
  - [`tests/unit/di_effect_core/injector/test_asyncio.py`](../../../../tests/unit/di_effect_core/injector/test_asyncio.py)
  - [`tests/unit/scripts/test_run_matrix_tests_logging.py`](../../../../tests/unit/scripts/test_run_matrix_tests_logging.py)
  - [`tests/unit/scripts/test_autonomous_evolve.py`](../../../../tests/unit/scripts/test_autonomous_evolve.py)
  - [`tests/unit/scripts/test_discover_skill_opportunities.py`](../../../../tests/unit/scripts/test_discover_skill_opportunities.py)
  - [`tests/unit/scripts/test_discover_refactor_opportunities.py`](../../../../tests/unit/scripts/test_discover_refactor_opportunities.py)
  - [`tests/unit/scripts/test_generate_quality_tool_inventory.py`](../../../../tests/unit/scripts/test_generate_quality_tool_inventory.py)
  - [`tests/unit/scripts/test_manage_temporal_runtime.py`](../../../../tests/unit/scripts/test_manage_temporal_runtime.py)
  - [`tests/unit/scripts/test_manage_temporal_schedules.py`](../../../../tests/unit/scripts/test_manage_temporal_schedules.py)
  - [`tests/unit/scripts/test_run_docker_shadow_exec.py`](../../../../tests/unit/scripts/test_run_docker_shadow_exec.py)
  - [`tests/unit/scripts/test_run_policy_change_flags.py`](../../../../tests/unit/scripts/test_run_policy_change_flags.py)
  - [`tests/unit/scripts/test_run_policy_defaults.py`](../../../../tests/unit/scripts/test_run_policy_defaults.py)
  - [`tests/unit/scripts/test_run_policy_list_mode.py`](../../../../tests/unit/scripts/test_run_policy_list_mode.py)
  - [`tests/unit/scripts/test_run_policy_steps_contracts.py`](../../../../tests/unit/scripts/test_run_policy_steps_contracts.py)
  - [`tests/unit/scripts/test_run_policy_steps_scope.py`](../../../../tests/unit/scripts/test_run_policy_steps_scope.py)
  - [`tests/unit/scripts/test_run_policy_work_tracking.py`](../../../../tests/unit/scripts/test_run_policy_work_tracking.py)
  - [`openspec/specs/proof-baseline/spec.md`](../../../specs/proof-baseline/spec.md)

- Interfaces, migrations, or operational risks:

  - no remote lifecycle or public product interface change is intended
  - compatibility surfaces that must preserve legacy spellings should use explicit compatibility routing, not `public = _private` shells
